from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Department

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'branch', 'department', 'role', 'is_staff', 'is_active')
    list_filter = ('branch', 'department', 'role', 'is_staff', 'is_active')
    search_fields = ('username', 'first_name', 'last_name', 'employee_id')

    fieldsets = UserAdmin.fieldsets + (
        ('ข้อมูลพนักงานและสาขา', {
            'fields': ('employee_id', 'branch', 'department', 'phone', 'role')
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('ข้อมูลพนักงานและสาขา', {
            'fields': ('employee_id', 'branch', 'department', 'phone', 'role')
        }),
    )
