from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin, TabularInline

from accounts.models import Address, User


class AddressInline(TabularInline):
    model = Address
    extra = 0
    fields = ('full_name', 'phone', 'address_type', 'city', 'state', 'postal_code', 'is_default')
    tab = True


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    list_display = ('username', 'email', 'full_name', 'role_badge', 'is_vendor_badge', 'is_active', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone')
    ordering = ('-date_joined',)
    inlines = [AddressInline]
    readonly_fields = ('date_joined', 'last_login', 'created_at')

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'phone', 'avatar')}),
        ('Role & verification', {'fields': ('role', 'is_phone_verified', 'is_email_verified')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined', 'created_at')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'role', 'password1', 'password2'),
        }),
    )

    @admin.display(description='Name')
    def full_name(self, obj):
        return obj.get_full_name() or '-'

    @admin.display(description='Role')
    def role_badge(self, obj):
        return obj.get_role_display()

    @admin.display(description='Vendor?', boolean=True)
    def is_vendor_badge(self, obj):
        return obj.is_vendor


@admin.register(Address)
class AddressAdmin(ModelAdmin):
    list_display = ('full_name', 'user', 'city', 'state', 'postal_code', 'address_type', 'is_default')
    list_filter = ('address_type', 'is_default', 'state')
    search_fields = ('full_name', 'phone', 'city', 'postal_code', 'user__username', 'user__email')
    autocomplete_fields = ('user',)
