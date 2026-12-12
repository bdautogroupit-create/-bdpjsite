# คู่มือการอัปเดตตัวกรองแยกตามสาขา (Dashboard & Ticket List)

1. แตกไฟล์ ZIP ทับลงในโปรเจกต์ (`templates/tickets/ticket_list.html` จะถูกอัปเดตให้มีแถบตัวกรองสาขาและสถานะทันที)
2. นำโค้ดใน `tickets/views_branch_filter_snippet.py` ไปอัปเดตในฟังก์ชัน `dashboard` และ `ticket_list` ของไฟล์ `tickets/views.py` (หรือส่งไฟล์ `tickets/views.py` เดิมให้ AI ช่วยแทรกโค้ดให้เพื่อไม่ให้กระทบฟังก์ชันอื่น)
3. นำโค้ดส่วนหัวจาก `templates/tickets/dashboard_filter_snippet.html` ไปวางด้านบนสุดของไฟล์ `templates/tickets/dashboard.html`
4. รันคำสั่งบันทึกและส่งขึ้น Render:
   git add . && git commit -m "Add branch filter to dashboard and ticket list" && git push
