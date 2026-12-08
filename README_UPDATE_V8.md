# คู่มืออัปเดตระบบ Service Desk (Version 8 - Latest)

1. แตกไฟล์ ZIP ทับลงในโฟลเดอร์โปรเจกต์หลัก (`-bdpjsite`)
   - `templates/accounts/login.html` และ `templates/registration/login.html` (แก้ redirect ไปหน้า `/` และใส่โลโก้ BD AUTO)
   - `templates/accounts/register.html` (หน้าลงทะเบียนพนักงานใหม่พร้อมโลโก้ BD AUTO)
   - `templates/tickets/ticket_print.html` (ใบแจ้งซ่อม A4 พร้อมโลโก้ BD AUTO)
   - `accounts/views.py` (ระบบลงทะเบียนรออนุมัติ + redirect ไปหน้า `/` หลัง Login)

2. เปิดไฟล์ `core/settings.py` เลื่อนลงไปล่างสุด แล้วตรวจสอบให้แน่ใจว่าตั้งค่าเป็น:
   ```python
   LOGIN_REDIRECT_URL = '/'
   LOGOUT_REDIRECT_URL = '/accounts/login/'
   ```
