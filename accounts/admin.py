from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

User = get_user_model()

if admin.site.is_registered(User):
    admin.site.unregister(User)

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'email', 'is_active', 'is_staff')
    list_filter = ('is_active', 'is_staff', 'is_superuser')
    actions = ['approve_users']

    @admin.action(description='✅ อนุมัติผู้ใช้งานที่เลือก (เปิดให้เข้าสู่ระบบ)')
    def approve_users(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'อนุมัติผู้ใช้งานเรียบร้อยแล้วจำนวน {updated} บัญชี')
