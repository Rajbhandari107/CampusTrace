from django.db import models
from django.contrib.auth.models import User

class Item(models.Model):
    STATUS_CHOICES = [
        ('Lost', 'Lost'),
        ('Found', 'Found'),
    ]
    CATEGORY_CHOICES = [
        ('ID Card', 'ID Card'),
        ('Electronics', 'Electronics'),
        ('Books', 'Books'),
        ('Clothing', 'Clothing'),
        ('Others', 'Others'),
    ]
    LIFECYCLE_CHOICES = [
        ('Active', 'Active'),
        ('Under Review', 'Under Review'),
        ('Resolved', 'Resolved'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reported_items')
    claimed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='won_items')
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    location = models.CharField(max_length=200)
    date = models.DateField()
    image = models.ImageField(upload_to='items/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)
    lifecycle_status = models.CharField(max_length=20, choices=LIFECYCLE_CHOICES, default='Active')

    def __str__(self):
        return f"{self.title} ({self.status})"

class Claim(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='claims')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField(help_text="Provide details to prove this item is yours or you found it.")
    additional_details = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Claim by {self.user.username} on {self.item.title}"

class PendingClaim(Claim):
    class Meta:
        proxy = True
        verbose_name = 'Pending Claim'
        verbose_name_plural = 'Pending Claims'
