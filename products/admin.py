from django.contrib import admin
from .models import Product

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'vendor', 'price', 'is_active', 'created_by', 'updated_by', 'created_at')
    list_filter = ('is_active', 'vendor')

    def save_model(self, request, obj, form, change):
        if not change:  # creating new
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)