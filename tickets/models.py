from django.db import models
from django.conf import settings
from assets.models import Branch, Location, Area, Asset

class Category(models.Model):
    CATEGORY_TYPE_CHOICES = [
        ('IT', 'งานซ่อม IT'),
        ('BUILDING', 'งานซ่อมอาคาร / สถานที่'),
    ]
    name = models.CharField(max_length=100, verbose_name="ชื่อหมวดหมู่")
    service_type = models.CharField(max_length=20, choices=CATEGORY_TYPE_CHOICES, default='IT', verbose_name="ประเภทงาน")

    class Meta:
        verbose_name = "หมวดหมู่งานซ่อม (IT / อาคาร)"
        verbose_name_plural = "หมวดหมู่งานซ่อม (IT / อาคาร)"

    def __str__(self):
        return f"[{self.get_service_type_display()}] {self.name}"


class Ticket(models.Model):
    SERVICE_TYPE_CHOICES = [
        ('IT', 'แจ้งซ่อม IT'),
        ('BUILDING', 'แจ้งซ่อมอาคาร'),
    ]
    PRIORITY_CHOICES = [
        ('LOW', 'ต่ำ'),
        ('MEDIUM', 'ปานกลาง'),
        ('HIGH', 'สูง'),
        ('URGENT', 'เร่งด่วนมาก'),
    ]
    STATUS_CHOICES = [
        ('OPEN', 'รอดำเนินการ'),
        ('IN_PROGRESS', 'กำลังดำเนินการ'),
        ('PENDING_PARTS', 'รออะไหล่ / ผู้รับเหมา'),
        ('RESOLVED', 'ซ่อมเสร็จแล้ว'),
        ('CLOSED', 'ปิดงาน'),
    ]

    service_type = models.CharField(max_length=20, choices=SERVICE_TYPE_CHOICES, default='IT', verbose_name="ประเภทการแจ้งซ่อม")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="สาขา")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="หมวดหมู่")
    title = models.CharField(max_length=200, verbose_name="หัวข้อปัญหา")
    description = models.TextField(verbose_name="รายละเอียดอาการเสีย")
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="สถานที่เกิดเหตุ")
    area = models.ForeignKey(Area, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="บริเวณที่เกิดเหตุ")
    asset = models.ForeignKey(Asset, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="อุปกรณ์ที่เสีย (ถ้ามี)")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='MEDIUM', verbose_name="ความเร่งด่วน")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN', verbose_name="สถานะ")
    image = models.ImageField(upload_to='ticket_images/', null=True, blank=True, verbose_name="รูปภาพประกอบหลัก")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='requested_tickets', verbose_name="ผู้แจ้งซ่อม")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets', verbose_name="ช่างผู้รับผิดชอบ")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="วันที่แจ้ง")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="อัปเดตล่าสุด")

    class Meta:
        verbose_name = "รายการใบแจ้งซ่อมทั้งหมด"
        verbose_name_plural = "รายการใบแจ้งซ่อมทั้งหมด"
        ordering = ['-created_at']

    def __str__(self):
        return f"#{self.id} - {self.title}"


class TicketImage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='images', verbose_name="ใบแจ้งซ่อม")
    image = models.ImageField(upload_to='ticket_images/', verbose_name="รูปภาพประกอบ")
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="เวลาที่อัปโหลด")

    class Meta:
        verbose_name = "รูปภาพประกอบใบแจ้งซ่อม"
        verbose_name_plural = "รูปภาพประกอบใบแจ้งซ่อม"
        ordering = ['id']

    def __str__(self):
        return f"Image #{self.id} for Ticket #{self.ticket.id}"


class TicketComment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='comments', verbose_name="ใบแจ้งซ่อม")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="ผู้บันทึก")
    message = models.TextField(verbose_name="ข้อความ / บันทึกการซ่อม")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="เวลาที่บันทึก")

    class Meta:
        verbose_name = "ประวัติการพูดคุย / คอมเมนต์"
        verbose_name_plural = "ประวัติการพูดคุย / คอมเมนต์"
        ordering = ['created_at']

    def __str__(self):
        return f"Comment on #{self.ticket.id} by {self.author}"


class TicketCommentImage(models.Model):
    comment = models.ForeignKey(TicketComment, on_delete=models.CASCADE, related_name='images', verbose_name="คอมเมนต์")
    image = models.ImageField(upload_to='comment_images/', verbose_name="รูปภาพประกอบคอมเมนต์")
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="เวลาที่อัปโหลด")

    class Meta:
        verbose_name = "รูปภาพในคอมเมนต์"
        verbose_name_plural = "รูปภาพในคอมเมนต์"
        ordering = ['id']

    def __str__(self):
        return f"CommentImage #{self.id} for Comment #{self.comment.id}"
