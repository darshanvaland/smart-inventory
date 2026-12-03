from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from core.models import SEOModel


class Shop(SEOModel):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending Approval'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        SUSPENDED = 'suspended', 'Suspended'

    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='shop')
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    logo = models.ImageField(upload_to='shops/logos/', blank=True, null=True)
    banner = models.ImageField(upload_to='shops/banners/', blank=True, null=True)
    description = models.TextField(blank=True)

    support_email = models.EmailField()
    support_phone = models.CharField(max_length=20)
    gst_number = models.CharField(max_length=20, blank=True)
    pan_number = models.CharField(max_length=20, blank=True)

    address_line = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=12, blank=True)

    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10.00,
                                           help_text='Platform commission % charged on each sale')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    rejection_reason = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    applied_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-applied_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            i = 1
            while Shop.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                i += 1
                slug = f"{base}-{i}"
            self.slug = slug
        super().save(*args, **kwargs)

    def approve(self):
        self.status = self.Status.APPROVED
        self.approved_at = timezone.now()
        self.is_active = True
        self.save(update_fields=['status', 'approved_at', 'is_active', 'updated_at'])

    def reject(self, reason=''):
        self.status = self.Status.REJECTED
        self.rejection_reason = reason
        self.save(update_fields=['status', 'rejection_reason', 'updated_at'])

    def suspend(self):
        self.status = self.Status.SUSPENDED
        self.is_active = False
        self.save(update_fields=['status', 'is_active', 'updated_at'])

    @property
    def can_sell(self):
        return self.status == self.Status.APPROVED and self.is_active
