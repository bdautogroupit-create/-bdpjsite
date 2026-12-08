# คู่มือการอัปเดตระบบสาขา (Branch) และแก้ไขหน้า Ticket Detail

⚠️ **คำแนะนำสำคัญ:** ไฟล์ในชุดนี้เป็นส่วนขยาย (Snippets) เพื่อป้องกันการเขียนทับฟิลด์เดิมใน `models.py` และ `admin.py` ของคุณ

## ขั้นตอนการอัปเดต

### 1. เพิ่มตารางสาขา (`Branch`) ใน `models.py`
1. เปิดไฟล์ `models.py` ของแอปที่เก็บ `Location` และ `Asset` (เช่น `assets/models.py`)
2. คัดลอกคลาส `Branch` จากไฟล์ `assets/models_branch_snippet.py` ไปวางไว้เหนือคลาส `Location`
3. เพิ่มฟิลด์ `branch = models.ForeignKey(Branch, ...)` เข้าไปในคลาส `Location` และอัปเดตฟังก์ชัน `__str__`

### 2. เพิ่มเมนูจัดการสาขาใน `admin.py`
1. เปิดไฟล์ `admin.py` ในแอปเดียวกัน
2. คัดลอก `BranchAdmin` จากไฟล์ `assets/admin_branch_snippet.py` ไปวาง และเพิ่ม `'branch'` ใน `list_display` และ `list_filter` ของ `LocationAdmin`

### 3. อัปเดตฐานข้อมูล (รันใน Terminal)
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. (รวมไฟล์แก้ Error หน้าดูรายละเอียดใบแจ้งซ่อม)
- ในโฟลเดอร์ `templates/tickets/ticket_detail_snippet.html` มีโค้ดแก้ไขจุดที่แสดงผล `ยังไม่มีผู้รับงาน` เก็บไว้ให้เรียบร้อยแล้วครับ
