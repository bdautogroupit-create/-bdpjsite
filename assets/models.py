# ไฟล์นี้ทำอะไร: โครงสร้างตารางข้อมูล: ประเภทอุปกรณ์ (AssetType) และอุปกรณ์ (Asset)
from django.db import models
from django.utils import timezone

from .utils import warranty_state as calc_warranty_state


class AssetType(models.Model):
    name = models.CharField("ประเภทอุปกรณ์", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "ประเภทอุปกรณ์"
        verbose_name_plural = "ประเภทอุปกรณ์"

    def __str__(self):
        return self.name


class Department(models.Model):
    """แผนก เช่น แผนกศูนย์บริการ แผนกศูนย์สี แผนกบุคคล (จัดการได้ที่เมนู ตั้งค่า > จัดการแผนก)"""
    name = models.CharField("แผนก", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "แผนก"
        verbose_name_plural = "แผนก"

    def __str__(self):
        return self.name


class Asset(models.Model):
    class Status(models.TextChoices):
        IN_USE = "ใช้งานอยู่", "ใช้งานอยู่"
        SPARE = "สำรอง", "สำรอง"
        REPAIR = "ส่งซ่อม", "ส่งซ่อม"
        DISPOSED = "จำหน่ายแล้ว", "จำหน่ายแล้ว"

    asset_no = models.CharField("รหัสทรัพย์สิน", max_length=50, unique=True)
    asset_type = models.ForeignKey(AssetType, on_delete=models.PROTECT, related_name="assets", verbose_name="ประเภท")
    branch = models.ForeignKey("servicedesk.Branch", on_delete=models.PROTECT, related_name="assets", verbose_name="สาขา")
    status = models.CharField("สถานะ", max_length=20, choices=Status.choices, default=Status.IN_USE)
    brand = models.CharField("ยี่ห้อ", max_length=100, blank=True)
    model_name = models.CharField("รุ่น", max_length=100, blank=True)
    serial_number = models.CharField("Serial Number", max_length=100, blank=True)
    user_name = models.CharField("ผู้ใช้งาน / ผู้รับผิดชอบ", max_length=100, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, null=True, blank=True,
                                   related_name="assets", verbose_name="แผนก")
    purchase_date = models.DateField("วันที่ซื้อ", null=True, blank=True)
    warranty_end = models.DateField("วันหมดประกัน", null=True, blank=True)
    remark = models.TextField("หมายเหตุ", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["branch__code", "asset_no"]
        verbose_name = "อุปกรณ์"
        verbose_name_plural = "อุปกรณ์"

    def __str__(self):
        return f"{self.asset_no} {self.asset_type}"

    @property
    def warranty_state(self):
        return calc_warranty_state(self.warranty_end, timezone.localdate())

    @property
    def warranty_days_left(self):
        """จำนวนวันที่เหลือก่อนหมดประกัน (ติดลบ = หมดแล้ว) None = ไม่ระบุ"""
        return None if self.warranty_end is None else (self.warranty_end - timezone.localdate()).days
