# คู่มืออัปเดตย้าย "สาขา (Branch)" ไปไว้ในฟอร์มแจ้งซ่อม

## ไฟล์ที่รวมอยู่ใน ZIP นี้
1. `assets/models.py` และ `assets/admin.py`: ตัดช่องเลือก "สาขา" ออกจากหน้าเพิ่มข้อมูลสถานที่และอาคาร (`Location`) เรียบร้อยแล้ว (ยังคงเมนู "ข้อมูลสาขา" ไว้ใน `/admin` เหมือนเดิม)
2. `tickets/models_branch_snippet.py`: โค้ดฟิลด์ `branch` สำหรับนำไปวางเพิ่มในคลาส `Ticket` ของไฟล์ `tickets/models.py`
3. `tickets/forms.py`: เพิ่มช่องเลือก **สาขา** (`-- เลือกสาขา --`) ในแบบฟอร์มแจ้งซ่อม IT และแจ้งซ่อมอาคาร
4. `tickets/notifications.py`: อัปเดตข้อความแจ้งเตือน LINE และ Email ให้ระบุชื่อ **สาขา** ทุกครั้งที่มีใบแจ้งซ่อมใหม่
5. `templates/tickets/ticket_print.html`: อัปเดตใบแจ้งซ่อมสำหรับพิมพ์ A4 ให้แสดงช่อง **สาขา** ในตาราง

## คำสั่งรันใน Terminal (GitHub Codespaces) หลังวางไฟล์
```bash
python manage.py makemigrations
python manage.py migrate
git add . && git commit -m "Move Branch selection to Ticket form" && git push
```
(เมื่อ Push ขึ้น GitHub แล้ว Render จะอัปเดตตารางฐานข้อมูล Neon ให้อัตโนมัติครับ)
