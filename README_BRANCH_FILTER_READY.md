# อัปเดตตัวกรองสาขา (Dashboard & รายการใบแจ้งซ่อม)

## ไฟล์ที่รวมอยู่ในชุดอัปเดตนี้
1. `tickets/views.py` — รองรับการกรองข้อมูลแยกตามสาขาในหน้า Dashboard, รายการใบแจ้งซ่อม และรายงาน Excel (.csv)
2. `templates/tickets/dashboard.html` — เพิ่มช่องเลือกสาขาด้านบนสุด, ในแถบดาวน์โหลด Excel (.csv) และเพิ่มคอลัมน์สาขาในตารางรายการล่าสุด
3. `templates/tickets/ticket_list.html` — เพิ่มช่องเลือกสาขาและสถานะ (`OPEN`, `IN_PROGRESS`, `PENDING_PARTS`, `RESOLVED`, `CLOSED`) พร้อมปุ่มล้างตัวกรอง

## คำสั่งอัปเดตขึ้น Render
```bash
git add tickets/views.py templates/tickets/dashboard.html templates/tickets/ticket_list.html
git commit -m "Add branch filter to dashboard, ticket list, and CSV export"
git push
```
