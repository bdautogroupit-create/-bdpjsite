# BD AUTO Service Desk - Full Release v2.0 (Cloud & Branch Ready)

ชุดไฟล์อัปเดตฉบับสมบูรณ์ที่รวมฟีเจอร์ทั้งหมดไว้พร้อมใช้งานบน Render, Neon PostgreSQL และ Cloudinary:
- ระบบสาขา (`Branch`) แยกออกจากสถานที่ (`Location`) และเลือกสาขาได้โดยตรงในฟอร์มแจ้งซ่อม IT / อาคาร
- ระบบลงทะเบียนพนักงานใหม่รออนุมัติ (`is_active = False`) พร้อมปุ่มอนุมัติใน `/admin`
- โลโก้ BD AUTO บนแถบเมนู หน้า Login หน้าลงทะเบียน และหัวกระดาษใบแจ้งซ่อม A4
- ระบบเก็บรูปภาพหน้างานถาวรบน Cloudinary (`requirements.txt` & `STORAGES`)
- ระบบแจ้งเตือนอัตโนมัติผ่าน LINE Messaging API และ Email

## หมายเหตุสำคัญก่อนแตกไฟล์ทับ
เนื่องจากโปรเจกต์ของคุณเพิ่มฟิลด์ `branch` ใน `tickets/models.py` เรียบร้อยแล้ว ไฟล์ ZIP นี้จะไม่เขียนทับ `tickets/models.py` และ `core/settings.py` เดิมของคุณ เพื่อรักษาโครงสร้างโปรเจกต์ที่กำลังรันออนไลน์อยู่บน Render ครับ
