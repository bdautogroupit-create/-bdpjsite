# คู่มืออัปเดตระบบ Service Desk (v7)

## สิ่งที่อัปเดตในเวอร์ชัน v7
1. **Login Redirect ไปหน้าภาพรวมสถิติ (`/tickets/dashboard/`) ทันที**
   - ตั้งค่า `LOGIN_REDIRECT_URL = '/tickets/dashboard/'` ใน `core/settings.py`
   - ตั้งค่า `<input type="hidden" name="next" value="/tickets/dashboard/">` ใน `templates/accounts/login.html` และ `accounts/views.py`
2. **ระบบลงทะเบียนพนักงานใหม่รออนุมัติ (`is_active = False`)**
   - ฟอร์มลงทะเบียนครบช่อง: รหัสพนักงาน, ชื่อ, นามสกุล, อีเมล, รหัสผ่าน (`accounts/forms.py`)
   - Admin กดอนุมัติได้ทันทีในหน้า `/admin` -> Users (`accounts/admin.py`)
3. **ระบบแจ้งเตือนอัตโนมัติ LINE Messaging API & Email**
   - ส่งแจ้งเตือนทันทีที่มีใบแจ้งซ่อมใหม่ (`tickets/notifications.py`, `tickets/signals.py`, `tickets/apps.py`)
