# BD AUTO Service Desk - Full Release v4.0 (Fixed Category service_type & Branch)

ชุดไฟล์ฉบับสมบูรณ์ที่แก้ไขชื่อฟิลด์ `service_type` ใน `Category` ให้ตรงกับ `tickets/admin.py` และฐานข้อมูล Neon เรียบร้อยแล้ว

## คำสั่งรันหลังแตกไฟล์ทับ (ใน GitHub Codespaces)
```bash
python manage.py makemigrations
python manage.py migrate
git add . && git commit -m "Release BD AUTO Service Desk v4.0" && git push
```
