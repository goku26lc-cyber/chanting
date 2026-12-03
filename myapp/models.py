from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class Guru(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    photo = models.CharField(max_length=200)
    dob = models.DateField()
    gender = models.CharField(max_length=10)
    description = models.CharField(max_length=200)
    place = models.CharField(max_length=100)
    pin = models.CharField(max_length=20)
    post = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    AUTHUSER = models.OneToOneField(User, on_delete=models.CASCADE)   
    
    
class Users(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    photo = models.CharField(max_length=200)
    dob = models.DateField()
    gender = models.CharField(max_length=10)
    birthstar = models.CharField(max_length=20)
    place = models.CharField(max_length=100)
    pin = models.CharField(max_length=20)
    post = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    AUTHUSER = models.OneToOneField(User, on_delete=models.CASCADE)   
    
class Review(models.Model):
    USER = models.ForeignKey(Users, on_delete=models.CASCADE)
    GURU = models.ForeignKey(Guru, on_delete=models.CASCADE)
    review = models.CharField(max_length=200)
    rating = models.IntegerField()
    date = models.DateField(auto_now_add=True)


# Complaint
class Complaint(models.Model):
    USER = models.ForeignKey(Users, on_delete=models.CASCADE)
    complaint = models.CharField(max_length=200)
    reply = models.CharField(max_length=200, default="pending")
    status = models.CharField(max_length=20, default="pending")
    date = models.DateField(auto_now_add=True)


# Chat
class Chat(models.Model):
    FROMID = models.ForeignKey(User,on_delete=models.CASCADE,related_name='sent_messages')
    TOID = models.ForeignKey(User,on_delete=models.CASCADE,related_name='received_messages')
    message = models.CharField(max_length=200)
    date_time = models.DateTimeField(auto_now_add=True)




# Video
class Video(models.Model):
    GURU = models.ForeignKey(Guru, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    video = models.CharField(max_length=200)
    description = models.CharField(max_length=200)
    date = models.DateField(auto_now_add=True)


    
class Request_for_guru(models.Model):
    USER = models.ForeignKey(Users, on_delete=models.CASCADE)
    GURU = models.ForeignKey(Guru, on_delete=models.CASCADE)
    req_date = models.DateField(default='2024-01-01')
    apr_date = models.DateField(default='2024-01-01')
    status = models.CharField(max_length=20, default="pending")
    

class Mantra(models.Model):
    GURU = models.ForeignKey(Guru, on_delete=models.CASCADE, related_name='mantras')
    title = models.CharField(max_length=200)
    mantra_text = models.TextField()
    description = models.TextField(blank=True)
    language = models.CharField(max_length=50, default='Sanskrit')
    deity = models.CharField(max_length=100, blank=True)
    meaning = models.TextField(blank=True)
    total_count_goal = models.IntegerField(default=100000)
    daily_limit = models.IntegerField(default=108)  # Daily chant limit
    order = models.IntegerField(default=0)  # Order of mantras to be completed
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'created_at']


class UserMantraProgress(models.Model):
    USER = models.ForeignKey(Users, on_delete=models.CASCADE, related_name='mantra_progress')
    MANTRA = models.ForeignKey(Mantra, on_delete=models.CASCADE, related_name='user_progress')
    total_chanted = models.IntegerField(default=0)  
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['USER', 'MANTRA']

class DailyChantingRecord(models.Model):
    USER = models.ForeignKey(Users, on_delete=models.CASCADE, related_name='daily_records')
    MANTRA = models.ForeignKey(Mantra, on_delete=models.CASCADE, related_name='daily_records')
    count = models.IntegerField(default=0)
    date = models.DateField(default='2024-01-01')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['USER', 'MANTRA', 'date']
        ordering = ['-date']

class ChantingSession(models.Model):
    USER = models.ForeignKey(Users, on_delete=models.CASCADE, related_name='sessions')
    MANTRA = models.ForeignKey(Mantra, on_delete=models.CASCADE, related_name='sessions')
    session_count = models.IntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(default=0)
    
    def calculate_duration(self):
        if self.ended_at:
            delta = self.ended_at - self.started_at
            self.duration_seconds = int(delta.total_seconds())
            self.save()


class SyncBatch(models.Model):
    USER = models.ForeignKey(Users, on_delete=models.CASCADE, related_name='sync_batches')
    batch_id = models.CharField(max_length=64)
    response_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['USER', 'batch_id']
