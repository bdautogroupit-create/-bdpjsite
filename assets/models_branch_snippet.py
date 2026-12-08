# -------------------------------------------------------------------------
# นำโค้ดส่วนนี้ไปเพิ่ม/ปรับปรุงในไฟล์ models.py ของแอปที่เก็บ Location & Asset
# (เช่น assets/models.py)
# -------------------------------------------------------------------------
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


# ในคลาส Location เดิม ให้เพิ่มฟิลด์ branch เข้าไปดังนี้:
# branch = models.ForeignKey(
#     Branch,
#     on_delete=models.CASCADE,
#     related_name='locations',
#     verbose_name="สาขา",
#     null=True,
#     blank=True
# )
#
# และปรับเมธอด __str__ ใน Location เป็น:
# def __str__(self):
#     branch_prefix = f"[{self.branch.code}] " if self.branch else ""
#     return f"{branch_prefix}{self.building} - ชั้น {self.floor} ({self.room})"
