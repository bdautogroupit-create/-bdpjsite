from django.db import models

class Location(models.Model):
    building = models.CharField(max_length=100, verbose_name="อาคาร")
    floor = models.CharField(max_length=50, verbose_name="ชั้น")
    room_or_zone = models.CharField(max_length=100, verbose_name="ห้อง / โซน")

    class Meta:
        verbose_name = "สถานที่ / อาคาร"
        verbose_name_plural = "ข้อมูลสถานที่และอาคาร"

    def __str__(self):
        return f"{self.building} - ชั้น {self.floor} ({self.room_or_zone})"

class Asset(models.Model):
    TYPE_CHOICES = (
        ('IT', 'อุปกรณ์ IT'),
        ('BUILDING', 'ระบบ/อุปกรณ์อาคาร'),
    )
    asset_code = models.CharField(max_length=50, unique=True, verbose_name="รหัสครุภัณฑ์")
    name = models.CharField(max_length=200, verbose_name="ชื่ออุปกรณ์")
    category_type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="ประเภท")
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="สถานที่ติดตั้ง")
    serial_number = models.CharField(max_length=100, blank=True, verbose_name="Serial Number")

    class Meta:
        verbose_name = "ครุภัณฑ์ / อุปกรณ์"
        verbose_name_plural = "ทะเบียนครุภัณฑ์และอุปกรณ์"

    def __str__(self):
        return f"[{self.asset_code}] {self.name}"
