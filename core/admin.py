from django.contrib import admin
from unfold.admin import ModelAdmin

from core.models import SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(ModelAdmin):
    fieldsets = (
        ('Branding', {'fields': ('site_name', 'tagline', 'logo', 'favicon')}),
        ('Default SEO', {'fields': ('default_meta_title', 'default_meta_description', 'default_og_image',
                                      'google_site_verification', 'google_analytics_id')}),
        ('Contact', {'fields': ('contact_email', 'contact_phone', 'address')}),
        ('Social', {'fields': ('facebook_url', 'instagram_url', 'twitter_url')}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
