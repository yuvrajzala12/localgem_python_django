from django.db import models
from django.conf import settings

# Create your models here.
class talentprofile(models.Model):
    name         = models.CharField(max_length=100)
    skill_type   = models.CharField(max_length=100, blank=True,default='')
    bio          = models.TextField(blank=True, default= '')
    experience   = models.TextField(blank=True,default= '')
    location     = models.CharField(max_length=100, blank=True, default= '')
    availability = models.CharField(max_length=100, blank=True,default= '')
    price_per_booking = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    talentimage  = models.ImageField(upload_to='talentimages/', blank=True)
    proof_video  = models.FileField(upload_to='proofvideos/', blank=True)  # 10s proof video
    is_verified  = models.BooleanField(default=False)  # admin marks verified
    is_booked    = models.BooleanField(default=False)
    rating       = models.FloatField(default=0.0)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)
 
    def __str__(self):
        return self.name
    
class Booking(models.Model):
    STATUS_CHOICES = (
        ('pending',   'Pending'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    talent     = models.ForeignKey(talentprofile, on_delete=models.CASCADE, related_name='bookings')
    client     = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='my_bookings')
    event_date = models.DateTimeField()
    price      = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    note       = models.TextField(blank=True)
    razorpay_order_id   = models.CharField(max_length=100, blank=True, default='')  
    razorpay_payment_id = models.CharField(max_length=100, blank=True, default='')   
    is_paid             = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    def __str__(self):
        return f"{self.talent.name} — {self.status}"

class Review(models.Model):
    talent      = models.ForeignKey(talentprofile, on_delete=models.CASCADE, related_name='reviews')
    reviewer    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='given_reviews')
    rating      = models.FloatField()
    review_text = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
 
    def __str__(self):
        return f"{self.reviewer} → {self.talent.name} ({self.rating}★)"        