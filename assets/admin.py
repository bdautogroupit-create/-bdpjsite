from django.contrib import admin
from .models import Branch, Location, Asset

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_active')
    search_fields = ('code', 'name')
    list_filter = ('is_active',)

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('building', 'floor', 'room')
    list_filter = ('building',)
    search_fields = ('building', 'floor', 'room')

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ('asset_code', 'name', 'asset_type', 'location', 'status')
    list_filter = ('asset_type', 'status', 'location')
    search_fields = ('asset_code', 'name', 'serial_number')
