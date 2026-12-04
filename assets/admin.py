# ไฟล์นี้ทำอะไร: หน้า /admin สำหรับจัดการประเภทอุปกรณ์และอุปกรณ์
from django.contrib import admin

from .models import Asset, AssetType, Department


@admin.register(AssetType)
class AssetTypeAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("asset_no", "asset_type", "branch", "brand", "model_name", "user_name", "department", "status", "warranty_end")
    list_filter = ("branch", "asset_type", "department", "status")
    search_fields = ("asset_no", "serial_number", "brand", "model_name", "user_name", "department")
