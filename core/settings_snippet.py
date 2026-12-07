# นำโค้ดส่วนนี้ไปวางต่อท้ายไฟล์ core/settings.py
import os
from dotenv import load_dotenv
load_dotenv()

# บังคับให้ไปหน้าภาพรวมสถิติ (Dashboard) ทันทีเมื่อ Login สำเร็จ
LOGIN_REDIRECT_URL = '/tickets/dashboard/'
LOGOUT_REDIRECT_URL = '/accounts/login/'

# ตั้งค่า Email SMTP
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
