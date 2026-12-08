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
    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name='locations',
        verbose_name="สาขา",
        null=True,
        blank=True,
    )
    building = models.CharField(max_length=100, verbose_name="อาคาร")
    floor = models.CharField(max_length=50, verbose_name="ชั้น")
    room = models.CharField(max_length=100, verbose_name="ห้อง / โซน")

    class Meta:
        verbose_name = "ข้อมูลสถานที่และอาคาร"
        verbose_name_plural = "ข้อมูลสถานที่และอาคาร"

    def __str__(self):
        branch_prefix = f"[{self.branch.code}] " if self.branch else ""
        return f"{branch_prefix}{self.building} - ชั้น {self.floor} ({self.room})"


class Asset(models.Model):
    ASSET_TYPE_CHOICES = [
        ('IT', 'อุปกรณ์ IT / คอมพิวเตอร์'),
        ('BUILDING', 'อุปกรณ์อาคาร / สาธารณูปโภค'),
    ]
    STATUS_CHOICES = [
        ('ACTIVE', 'ใช้งานปกติ'),
        ('REPAIR', 'อยู่ระหว่างส่งซ่อม'),
        ('RETIRED', 'จำหน่ายออก / ชำรุดถาวร'),
    ]

    asset_code = models.CharField(max_length=50, unique=True, verbose_name="รหัสครุภัณฑ์")
    name = models.CharField(max_length=200, verbose_name="ชื่ออุปกรณ์ / ครุภัณฑ์")
    asset_type = models.CharField(
        max_length=20,
        choices=ASSET_TYPE_CHOICES,
        default='IT',
        verbose_name="ประเภทครุภัณฑ์",
    )
    brand_model = models.CharField(max_length=150, blank=True, null=True, verbose_name="ยี่ห้อ / รุ่น")
    serial_number = models.CharField(max_length=100, blank=True, null=True, verbose_name="Serial Number (S/N)")
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assets',
        verbose_name="สถานที่ติดตั้ง",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE',
        verbose_name="สถานะการใช้งาน",
    )
    note = models.TextField(blank=True, null=True, verbose_name="หมายเหตุเพิ่มเติม")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="วันที่บันทึก")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="อัปเดตล่าสุด")

    class Meta:
        verbose_name = "ทะเบียนครุภัณฑ์และอุปกรณ์"
        verbose_name_plural = "ทะเบียนครุภัณฑ์และอุปกรณ์"
        ordering = ['asset_code']

    def __str__(self):
        return f"[{self.asset_code}] {self.name}"
