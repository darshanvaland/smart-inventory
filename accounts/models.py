from django.contrib.auth.models import AbstractUser
from django.db import models

# Create your models here.

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN" , "Admin"
        VENDOR = "VENDOR" , "Vendor"
        CUSTOMER = "CUSTOMER" , "Customer"

    role = models.CharField(max_length=10 ,choices=Role.choices, default=Role.CUSTOMER)

    def __str__(self):
        return f"{self.username} ({self.role})"