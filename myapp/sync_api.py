"""Low-traffic mobile API for the japa counter.

Two endpoints replace the old "one request per button press" flow:

  GET  /api/japa-today/   one call that returns every mantra + today's counts
  POST /api/sync-japa/    uploads a batch of offline counts (idempotent)

The server is always the final authority for the daily limit and the total
goal. The phone enforces the same limits locally so the user gets instant
feedback, but anything the phone sends is clamped here.
"""
import datetime
import uuid

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from myapp.models import (
    DailyChantingRecord, Mantra, SyncBatch, UserMantraProgress, Users,
)

MAX_ENTRIES_PER_BATCH = 200
MAX_COUNT_PER_ENTRY = 20000      # sanity cap, far above any real daily limit
MAX_OFFLINE_DAYS = 2             # accept counts up to 2 days old


class SyncThrottle(UserRateThrottle):
    # The global 'user' rate (1000/day) is too low for a sync-every-minute app.
    scope = 'sync'
    rate = '3000/day'


class SyncEntrySerializer(serializers.Serializer):
    mantra_id = serializers.IntegerField(min_value=1)
    date = serializers.DateField()
    count = serializers.IntegerField(min_value=1, max_value=MAX_COUNT_PER_ENTRY)


class SyncRequestSerializer(serializers.Serializer):
    batch_id = serializers.CharField(max_length=64)
    entries = SyncEntrySerializer(many=True, allow_empty=False, max_length=MAX_ENTRIES_PER_BATCH)

    def validate_batch_id(self, value):
        try:
            uuid.UUID(value)
        except ValueError:
            raise serializers.ValidationError('batch_id must be a UUID')
        return value


def _mantra_state(mantra, daily, progress):
    return {
        'mantra_id': mantra.id,
        'daily_limit': mantra.daily_limit,
        'daily_count': daily.count if daily else 0,
        'remaining_today': max(mantra.daily_limit - (daily.count if daily else 0), 0),
        'total_goal': mantra.total_count_goal,
        'total_chanted': progress.total_chanted if progress else 0,
        'mantra_completed': bool(progress and progress.is_completed),
    }


def _get_profile(request):
    return Users.objects.filter(AUTHUSER=request.user).first()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def japa_today(request):
    """Everything the counter screen needs, in a single request."""
    profile = _get_profile(request)
    if profile is None:
        return Response({'status': 'no', 'message': 'Not a user account'},
                        status=status.HTTP_403_FORBIDDEN)

    today = timezone.localdate()
    mantras = Mantra.objects.filter(is_active=True)
    guru_id = request.query_params.get('guru_id')
    if guru_id:
        mantras = mantras.filter(GURU_id=guru_id)

    progress_by_mantra = {
        p.MANTRA_id: p for p in
        UserMantraProgress.objects.filter(USER=profile, MANTRA__in=mantras)
    }
    daily_by_mantra = {
        d.MANTRA_id: d for d in
        DailyChantingRecord.objects.filter(USER=profile, MANTRA__in=mantras, date=today)
    }

    data = []
    for m in mantras:
        item = _mantra_state(m, daily_by_mantra.get(m.id), progress_by_mantra.get(m.id))
        item.update({
            'title': m.title,
            'mantra_text': m.mantra_text,
            'meaning': m.meaning,
            'language': m.language,
            'deity': m.deity,
            'order': m.order,
        })
        data.append(item)

    return Response({'status': 'ok', 'server_date': today.isoformat(), 'mantras': data})


def _apply_entry(profile, entry, today):
    """Apply one (mantra, date, count) entry. Returns a result dict."""
    result = {'mantra_id': entry['mantra_id'], 'date': entry['date'].isoformat(),
              'requested': entry['count'], 'accepted': 0, 'reason': None}

    if entry['date'] > today or (today - entry['date']).days > MAX_OFFLINE_DAYS:
        result['reason'] = 'date_out_of_range'
        return result

    mantra = Mantra.objects.filter(id=entry['mantra_id'], is_active=True).first()
    if mantra is None:
        result['reason'] = 'unknown_mantra'
        return result

    progress, _ = UserMantraProgress.objects.select_for_update().get_or_create(
        USER=profile, MANTRA=mantra)
    daily, _ = DailyChantingRecord.objects.select_for_update().get_or_create(
        USER=profile, MANTRA=mantra, date=entry['date'])

    room_today = max(mantra.daily_limit - daily.count, 0)
    room_total = max(mantra.total_count_goal - progress.total_chanted, 0)
    if progress.is_completed:
        room_total = 0

    accepted = min(entry['count'], room_today, room_total)
    if accepted < entry['count']:
        if progress.is_completed or room_total == 0:
            result['reason'] = 'mantra_completed'
        else:
            result['reason'] = 'daily_limit_reached'

    now = timezone.now()
    if accepted:
        daily.count += accepted
        if daily.count >= mantra.daily_limit and not daily.is_completed:
            daily.is_completed = True
            daily.completed_at = now
        daily.save()

        progress.total_chanted += accepted
        if progress.total_chanted >= mantra.total_count_goal and not progress.is_completed:
            progress.is_completed = True
            progress.completed_at = now
        progress.save()

    result['accepted'] = accepted
    result.update(_mantra_state(mantra, daily, progress))
    return result


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([SyncThrottle])
def sync_japa(request):
    """Accept a batch of offline counts. Safe to retry with the same batch_id."""
    profile = _get_profile(request)
    if profile is None:
        return Response({'status': 'no', 'message': 'Not a user account'},
                        status=status.HTTP_403_FORBIDDEN)

    ser = SyncRequestSerializer(data=request.data)
    if not ser.is_valid():
        return Response({'status': 'no', 'message': ser.errors},
                        status=status.HTTP_400_BAD_REQUEST)

    batch_id = ser.validated_data['batch_id']
    entries = ser.validated_data['entries']

    existing = SyncBatch.objects.filter(USER=profile, batch_id=batch_id).first()
    if existing:
        return Response(existing.response_json)

    today = timezone.localdate()
    try:
        with transaction.atomic():
            # Claim the batch first; the unique constraint blocks a parallel retry.
            batch = SyncBatch.objects.create(USER=profile, batch_id=batch_id)
            results = [_apply_entry(profile, e, today) for e in entries]
            payload = {'status': 'ok', 'server_date': today.isoformat(), 'results': results}
            batch.response_json = payload
            batch.save(update_fields=['response_json'])
    except IntegrityError:
        existing = SyncBatch.objects.filter(USER=profile, batch_id=batch_id).first()
        if existing and existing.response_json:
            return Response(existing.response_json)
        return Response({'status': 'retry', 'message': 'Batch is being processed'},
                        status=status.HTTP_409_CONFLICT)

    return Response(payload)
