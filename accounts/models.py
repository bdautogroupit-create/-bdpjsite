from django.contrib.auth.models import AbstractUser
from django.db import models
from assets.models import Branch

class Department(models.Model):
    name = models.CharField(max_length=100, verbose_name="ชื่อแผนก")

    class Meta:
        verbose_name = "แผนก"
        verbose_name_plural = "ข้อมูลแผนก"

    def __str__(self):
        return self.name

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('USER', 'ผู้แจ้งซ่อมทั่วไป'),
        ('IT_TECH', 'ช่างเทคนิค IT'),
        ('MAINT_TECH', 'ช่างซ่อมบำรุงอาคาร'),
        ('MANAGER', 'หัวหน้างาน / ผู้ดูแลระบบ'),
    )
    employee_id = models.CharField(max_length=20, blank=True, verbose_name="รหัสพนักงาน")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="สาขาที่สังกัด")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="แผนก")
    phone = models.CharField(max_length=20, blank=True, verbose_name="เบอร์ติดต่อภายใน")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='USER', verbose_name="สิทธิ์การใช้งาน")

    class Meta:
        verbose_name = "ผู้ใช้งาน"
        verbose_name_plural = "ข้อมูลผู้ใช้งาน"
