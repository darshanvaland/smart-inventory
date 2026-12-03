from django.db import models


class SEOModel(models.Model):
    """Abstract mixin giving any catalog model editable SEO fields."""
    meta_title = models.CharField(max_length=160, blank=True, help_text='Leave blank to auto-generate from name.')
    meta_description = models.CharField(max_length=255, blank=True, help_text='Shown in Google search results (~155 chars).')
    meta_keywords = models.CharField(max_length=255, blank=True)

    class Meta:
        abstract = True

    def resolved_meta_title(self, fallback=''):
        return (self.meta_title or fallback or '').strip()

    def resolved_meta_description(self, fallback=''):
        return (self.meta_description or fallback or '').strip()


class SiteSettings(models.Model):
    """Singleton row holding global store + SEO configuration, editable from the admin."""
    site_name = models.CharField(max_length=100, default='Smart Inventory')
    tagline = models.CharField(max_length=255, blank=True)
    logo = models.ImageField(upload_to='site/', blank=True, null=True)
    favicon = models.ImageField(upload_to='site/', blank=True, null=True)
    default_meta_title = models.CharField(max_length=160, blank=True)
    default_meta_description = models.CharField(max_length=255, blank=True)
    default_og_image = models.ImageField(upload_to='site/', blank=True, null=True)
    google_site_verification = models.CharField(max_length=255, blank=True)
    google_analytics_id = models.CharField(max_length=50, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=255, blank=True)
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return self.site_name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
