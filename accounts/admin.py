from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Department, CustomUser

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'employee_id', 'department', 'role', 'is_staff')
    list_filter = ('role', 'department', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('ข้อมูลพนักงานและสิทธิ์ Service Desk', {'fields': ('employee_id', 'department', 'phone', 'role')}),
    )
