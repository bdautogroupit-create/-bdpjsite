from django.db import models

class Branch(models.Model):
    code = models.CharField(max_length=20, unique=True, verbose_name="รหัสสาขา")
    name = models.CharField(max_length=150, verbose_name="ชื่อสาขา")
    address = models.TextField(blank=True, null=True, verbose_name="ที่อยู่ / เบอร์ติดต่อ")
    is_active = models.BooleanField(default=True, verbose_name="เปิดใช้งาน")

    class Meta:
        verbose_name = "ข้อมูลสาขา"
        verbose_name_plural = "ข้อมูลสาขา"
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"

class Location(models.Model):
    name = models.CharField(max_length=150, verbose_name="ชื่อสถานที่")

    class Meta:
        verbose_name = "ข้อมูลสถานที่"
        verbose_name_plural = "ข้อมูลสถานที่"
        ordering = ['name']

    def __str__(self):
        return self.name

class Area(models.Model):
    name = models.CharField(max_length=150, verbose_name="ชื่อบริเวณ")

    class Meta:
        verbose_name = "ข้อมูลบริเวณ"
        verbose_name_plural = "ข้อมูลบริเวณ"
        ordering = ['name']

    def __str__(self):
        return self.name
