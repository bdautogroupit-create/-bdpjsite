# ไฟล์นี้ทำอะไร: ตั้งชื่อแอป assets (ทะเบียนอุปกรณ์ IT) ให้ Django รู้จัก
from django.apps import AppConfig


class AssetsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "assets"
    verbose_name = "ทะเบียนอุปกรณ์ IT"
