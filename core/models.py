from django.db import models
from django.utils import timezone


class User(models.Model):
 name=models.CharField(max_length=100)
 mobile=models.CharField(max_length=20,unique=True)
 email=models.EmailField(blank=True)
 password_hash=models.CharField(max_length=255)
 role=models.CharField(max_length=20)
 verified=models.BooleanField(default=False)
 active=models.BooleanField(default=True)
 created_at=models.DateTimeField(default=timezone.now)
 def __str__(self): return f'{self.name} ({self.role})'


class Mechanic(models.Model):
 user=models.OneToOneField(User,on_delete=models.CASCADE,related_name='mechanic')
 specialization=models.CharField(max_length=100,default='General')
 experience=models.PositiveIntegerField(default=0)
 service_area=models.CharField(max_length=150,blank=True)
 available=models.BooleanField(default=True)
 approved=models.BooleanField(default=False)
 lat=models.FloatField(null=True,blank=True)
 lng=models.FloatField(null=True,blank=True)


class Vehicle(models.Model):
 customer=models.ForeignKey(User,on_delete=models.CASCADE,related_name='vehicles')
 number=models.CharField(max_length=30)
 model=models.CharField(max_length=100)
 vehicle_type=models.CharField(max_length=50,default='Car')


class MaintenanceReminder(models.Model):
 customer=models.ForeignKey(User,on_delete=models.CASCADE,related_name='reminders')
 vehicle=models.ForeignKey(Vehicle,on_delete=models.CASCADE)
 title=models.CharField(max_length=120)
 due_date=models.DateField()
 notes=models.TextField(blank=True)
 completed=models.BooleanField(default=False)
 created_at=models.DateTimeField(default=timezone.now)


class ServiceRequest(models.Model):
 customer=models.ForeignKey(User,on_delete=models.CASCADE,related_name='service_requests')
 mechanic=models.ForeignKey(Mechanic,null=True,blank=True,on_delete=models.SET_NULL,related_name='service_requests')
 vehicle=models.ForeignKey(Vehicle,null=True,blank=True,on_delete=models.SET_NULL)
 issue=models.CharField(max_length=100)
 description=models.TextField(blank=True)
 lat=models.FloatField(null=True,blank=True)
 lng=models.FloatField(null=True,blank=True)
 status=models.CharField(max_length=30,default='REQUESTED')
 estimated_cost=models.FloatField(default=0)
 estimate_status=models.CharField(max_length=20,default='NOT_SENT')
 estimate_notes=models.TextField(blank=True)
 final_cost=models.FloatField(default=0)
 invoice_status=models.CharField(max_length=20,default='NOT_SENT')
 invoice_notes=models.TextField(blank=True)
 created_at=models.DateTimeField(default=timezone.now)
 updated_at=models.DateTimeField(auto_now=True)


class Message(models.Model):
 request=models.ForeignKey(ServiceRequest,on_delete=models.CASCADE,related_name='messages')
 sender=models.ForeignKey(User,on_delete=models.CASCADE)
 body=models.TextField()
 created_at=models.DateTimeField(default=timezone.now)


class Location(models.Model):
 request=models.ForeignKey(ServiceRequest,on_delete=models.CASCADE,related_name='locations')
 mechanic=models.ForeignKey(Mechanic,on_delete=models.CASCADE)
 lat=models.FloatField()
 lng=models.FloatField()
 created_at=models.DateTimeField(default=timezone.now)


class Rating(models.Model):
 request=models.OneToOneField(ServiceRequest,on_delete=models.CASCADE)
 customer=models.ForeignKey(User,on_delete=models.CASCADE)
 mechanic=models.ForeignKey(Mechanic,on_delete=models.CASCADE)
 stars=models.PositiveSmallIntegerField()
 review=models.TextField(blank=True)


class Notification(models.Model):
 recipient=models.ForeignKey(User,on_delete=models.CASCADE,related_name='notifications')
 request=models.ForeignKey(ServiceRequest,null=True,blank=True,on_delete=models.CASCADE,related_name='notifications')
 title=models.CharField(max_length=120)
 body=models.TextField(blank=True)
 read=models.BooleanField(default=False)
 created_at=models.DateTimeField(default=timezone.now)


class OTP(models.Model):
 mobile=models.CharField(max_length=20)
 code=models.CharField(max_length=6)
 purpose=models.CharField(max_length=30)
 expires_at=models.DateTimeField()
