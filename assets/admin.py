from django.contrib import admin
from .models import Location, Asset

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('building', 'floor', 'room_or_zone')
    list_filter = ('building', 'floor')
    search_fields = ('building', 'room_or_zone')

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ('asset_code', 'name', 'category_type', 'location', 'serial_number')
    list_filter = ('category_type', 'location__building')
    search_fields = ('asset_code', 'name', 'serial_number')
