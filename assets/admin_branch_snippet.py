# -------------------------------------------------------------------------
# นำโค้ดส่วนนี้ไปเพิ่ม/ปรับปรุงในไฟล์ admin.py ของแอปที่เก็บ Location & Asset
# (เช่น assets/admin.py)
# -------------------------------------------------------------------------
from django.contrib import admin
from .models import Branch, Location

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_active')
    search_fields = ('code', 'name')
    list_filter = ('is_active',)

# หากมี LocationAdmin เดิมอยู่แล้ว ให้เพิ่ม 'branch' เข้าไปใน list_display และ list_filter
# ตัวอย่าง:
# @admin.register(Location)
# class LocationAdmin(admin.ModelAdmin):
#     list_display = ('branch', 'building', 'floor', 'room')
#     list_filter = ('branch', 'building')
#     search_fields = ('branch__code', 'branch__name', 'building', 'floor', 'room')
