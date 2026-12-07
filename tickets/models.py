from django.db import models
from django.conf import settings
from assets.models import Location, Asset

class Category(models.Model):
    TYPE_CHOICES = (
        ('IT', 'งานซ่อม IT'),
        ('BUILDING', 'งานซ่อมอาคาร'),
    )
    name = models.CharField(max_length=100, verbose_name="หมวดหมู่งานซ่อม")
    service_type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="ประเภทงาน")

    class Meta:
        verbose_name = "หมวดหมู่งานซ่อม"
        verbose_name_plural = "หมวดหมู่งานซ่อม (IT / อาคาร)"

    def __str__(self):
        return f"[{self.get_service_type_display()}] {self.name}"

class Ticket(models.Model):
    TYPE_CHOICES = (
        ('IT', 'แจ้งซ่อม IT'),
        ('BUILDING', 'แจ้งซ่อมอาคาร/สถานที่'),
    )
    PRIORITY_CHOICES = (
        ('LOW', 'ต่ำ (ไม่เร่งด่วน)'),
        ('MEDIUM', 'ปานกลาง'),
        ('HIGH', 'สูง (กระทบการทำงาน)'),
        ('CRITICAL', 'วิกฤต (เร่งด่วนที่สุด)'),
    )
    STATUS_CHOICES = (
        ('OPEN', 'รอดำเนินการ'),
        ('IN_PROGRESS', 'กำลังดำเนินการซ่อม'),
        ('PENDING_PARTS', 'รออะไหล่'),
        ('RESOLVED', 'ซ่อมเสร็จแล้ว'),
        ('CLOSED', 'ปิดงาน'),
    )

    title = models.CharField(max_length=200, verbose_name="หัวข้อปัญหา")
    description = models.TextField(verbose_name="รายละเอียดอาการเสีย")
    service_type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="ประเภทบริการ")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, verbose_name="หมวดหมู่")
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, verbose_name="สถานที่เกิดเหตุ")
    asset = models.ForeignKey(Asset, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="อุปกรณ์ที่เสีย (ถ้ามี)")
    
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='MEDIUM', verbose_name="ความเร่งด่วน")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN', verbose_name="สถานะงาน")
    image = models.ImageField(upload_to='tickets/%Y/%m/', null=True, blank=True, verbose_name="รูปภาพประกอบ")
    
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='requested_tickets', verbose_name="ผู้แจ้งซ่อม")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets', verbose_name="ช่างผู้รับผิดชอบ")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="วันที่แจ้ง")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="อัปเดตล่าสุด")

    class Meta:
        verbose_name = "ใบแจ้งซ่อม"
        verbose_name_plural = "รายการใบแจ้งซ่อมทั้งหมด"

    def __str__(self):
        return f"#{self.id} - {self.title} ({self.get_status_display()})"

class TicketComment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='comments', verbose_name="ใบแจ้งซ่อม")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="ผู้แสดงความคิดเห็น")
    message = models.TextField(verbose_name="ข้อความ")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="เวลาที่ส่ง")

    class Meta:
        verbose_name = "บันทึกการพูดคุย"
        verbose_name_plural = "ประวัติการพูดคุย / คอมเมนต์"
        ordering = ['created_at']

    def __str__(self):
        return f"#{self.ticket.id} - {self.author.username}: {self.message[:20]}"
