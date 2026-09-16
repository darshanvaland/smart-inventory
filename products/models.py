from django.db import models
from django.conf import settings
from core.models import BaseModel

class Product(BaseModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    vendor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'VENDOR'},
        related_name="products"
    )

    def __str__(self):
        return f"{self.name} ({self.vendor.username})"