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
    managed_branches = models.ManyToManyField(
        Branch,
        blank=True,
        related_name='managers',
        verbose_name="สาขาที่ดูแลเพิ่มเติม (กรณีดูแลหลายสาขา)"
    )
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="แผนก")
    phone = models.CharField(max_length=20, blank=True, verbose_name="เบอร์ติดต่อภายใน")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='USER', verbose_name="สิทธิ์การใช้งาน")

    def get_allowed_branches(self):
        if self.is_staff or self.is_superuser:
            return Branch.objects.filter(is_active=True)
        branch_ids = set(self.managed_branches.values_list('id', flat=True))
        if self.branch_id:
            branch_ids.add(self.branch_id)
        if branch_ids:
            return Branch.objects.filter(id__in=branch_ids, is_active=True)
        return Branch.objects.none()


    class Meta:
        verbose_name = "ผู้ใช้งาน"
        verbose_name_plural = "ข้อมูลผู้ใช้งาน"
