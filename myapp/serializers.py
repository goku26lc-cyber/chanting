from rest_framework import serializers
from myapp.models import (
    User, Guru, Mantra, Video, Users, 
    Request_for_guru, Review, Complaint, 
    Chat, DailyChantingRecord, UserMantraProgress
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = Users
        fields = ['id', 'name', 'email', 'phone', 'gender', 'birthstar', 
                 'place', 'district', 'post', 'pin', 'dob', 'photo', 
                 'country', 'state']

class GuruSerializer(serializers.ModelSerializer):
    class Meta:
        model = Guru
        fields = ['id', 'name', 'email', 'phone', 'place', 'district', 
                 'post', 'description', 'pin', 'dob', 'photo', 'state']

class MantraSerializer(serializers.ModelSerializer):
    class Meta:
        model = Mantra
        fields = ['id', 'title', 'mantra_text', 'description', 'daily_limit',
                 'language', 'deity', 'meaning', 'total_count_goal', 'order']

class VideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Video
        fields = ['id', 'title', 'video', 'description']

class RequestSerializer(serializers.ModelSerializer):
    guru_name = serializers.CharField(source='GURU.name', read_only=True)
    user_name = serializers.CharField(source='USER.name', read_only=True)
    
    class Meta:
        model = Request_for_guru
        fields = ['id', 'USER', 'GURU', 'guru_name', 'user_name', 
                 'status', 'req_date', 'apr_date']

class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='USER.name', read_only=True)
    
    class Meta:
        model = Review
        fields = ['id', 'USER', 'GURU', 'review', 'rating', 'date']

class ComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = ['id', 'USER', 'complaint', 'date', 'status', 'reply']

class ChatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chat
        fields = ['id', 'FROMID', 'TOID', 'message', 'date_time']

class UserMantraProgressSerializer(serializers.ModelSerializer):
    mantra_title = serializers.CharField(source='MANTRA.title', read_only=True)
    
    class Meta:
        model = UserMantraProgress
        fields = ['id', 'USER', 'MANTRA', 'mantra_title', 'total_chanted', 
                 'is_completed', 'completed_at']

class DailyChantingRecordSerializer(serializers.ModelSerializer):
    mantra_title = serializers.CharField(source='MANTRA.title', read_only=True)
    
    class Meta:
        model = DailyChantingRecord
        fields = ['id', 'USER', 'MANTRA', 'mantra_title', 'date', 
                 'count', 'is_completed', 'completed_at']

class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField()
    email = serializers.EmailField()
    phone_no = serializers.CharField()
    Gender = serializers.CharField()
    place = serializers.CharField()
    District = serializers.CharField()
    Post = serializers.CharField()
    PinCode = serializers.CharField()
    DOB = serializers.DateField()
    photo = serializers.ImageField()
    state = serializers.CharField()
    country = serializers.CharField()
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    birth_star = serializers.CharField()
    
    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError("Passwords don't match")
        if User.objects.filter(username=data['email']).exists():
            raise serializers.ValidationError("Email already exists")
        return data

class LoginSerializer(serializers.Serializer):
    Username = serializers.CharField()
    Password = serializers.CharField(write_only=True)

class ChangePasswordSerializer(serializers.Serializer):
    current_pass = serializers.CharField()
    new_pass = serializers.CharField()
    confirm_pass = serializers.CharField()
    
    def validate(self, data):
        if data['new_pass'] != data['confirm_pass']:
            raise serializers.ValidationError("New passwords don't match")
        return data

class ForgetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()