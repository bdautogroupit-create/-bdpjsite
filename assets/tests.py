# ไฟล์นี้ทำอะไร: ชุดทดสอบอัตโนมัติของระบบทะเบียนอุปกรณ์ IT รันด้วย: python manage.py test assets
import io
from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from servicedesk.models import Branch, Category, Ticket

from .models import Asset, AssetType, Department
from .utils import warranty_state


class WarrantyStateTests(SimpleTestCase):
    def test_states(self):
        today = date(2026, 6, 1)
        self.assertEqual(warranty_state(None, today), "")
        self.assertEqual(warranty_state(date(2026, 5, 31), today), "หมดประกันแล้ว")
        self.assertEqual(warranty_state(date(2026, 6, 1), today), "ใกล้หมดประกัน")  # วันนี้ยังไม่หมด
        self.assertEqual(warranty_state(date(2026, 8, 30), today), "ใกล้หมดประกัน")  # พอดี 90 วัน
        self.assertEqual(warranty_state(date(2026, 8, 31), today), "ในประกัน")


def make_asset(no, atype, branch, status="ใช้งานอยู่", warranty_days=None, **extra):
    end = timezone.localdate() + timedelta(days=warranty_days) if warranty_days is not None else None
    return Asset.objects.create(asset_no=no, asset_type=atype, branch=branch, status=status, warranty_end=end, **extra)


class AssetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        User.objects.create_superuser("admin", "a@example.com", "pw")
        User.objects.create_user("nobody", password="pw")  # ไม่มีสิทธิ์
        reader = User.objects.create_user("reader", password="pw")  # ดูอุปกรณ์ได้อย่างเดียว
        reader.user_permissions.add(Permission.objects.get(codename="view_asset"))

        cls.sk = Branch.objects.create(code="BDSK", name="สงขลา")
        cls.nr = Branch.objects.create(code="BDNR", name="นราธิวาส")
        cls.nb = AssetType.objects.create(name="โน้ตบุ๊ก")
        cls.pc = AssetType.objects.create(name="คอมพิวเตอร์")
        cls.dept_a = Department.objects.create(name="แผนกศูนย์บริการ")
        cls.dept_b = Department.objects.create(name="แผนกบุคคล")
        make_asset("NB-001", cls.nb, cls.sk, warranty_days=30, brand="Dell", user_name="สมชาย", department=cls.dept_a)   # ประกันใกล้หมด
        make_asset("PC-001", cls.pc, cls.sk, warranty_days=-10, department=cls.dept_b)                                   # หมดประกันแล้ว
        make_asset("NB-002", cls.nb, cls.nr, status="ส่งซ่อม", warranty_days=400)                # ในประกัน
        make_asset("PC-002", cls.pc, cls.nr, status="จำหน่ายแล้ว", warranty_days=-100)           # จำหน่ายแล้ว ไม่นับประกัน
        make_asset("PC-003", cls.pc, cls.nr, status="สำรอง")                                      # ไม่ระบุประกัน

    def test_needs_login_and_permission(self):
        for name in ("asset_dashboard", "asset_list", "asset_export", "asset_add"):
            self.assertEqual(self.client.get(reverse(f"assets:{name}")).status_code, 302, name)
        self.client.login(username="nobody", password="pw")
        for name in ("asset_dashboard", "asset_list", "asset_export", "asset_add", "assettype_list", "department_list"):
            self.assertEqual(self.client.get(reverse(f"assets:{name}")).status_code, 403, name)

    def test_read_only_user(self):
        self.client.login(username="reader", password="pw")
        r = self.client.get(reverse("assets:asset_list"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "ทะเบียนอุปกรณ์ IT")   # เห็นเมนู
        self.assertNotContains(r, "เพิ่มอุปกรณ์")      # แต่ไม่มีปุ่มเพิ่ม
        self.assertEqual(self.client.get(reverse("assets:asset_add")).status_code, 403)
        self.assertEqual(self.client.get(reverse("assets:assettype_list")).status_code, 403)

    def test_list_filters(self):
        self.client.login(username="admin", password="pw")
        url = reverse("assets:asset_list")
        count = lambda **p: self.client.get(url, p).context["paginator"].count
        self.assertEqual(count(), 5)
        self.assertEqual(count(branch="BDSK"), 2)
        self.assertEqual(count(type="โน้ตบุ๊ก"), 2)
        self.assertEqual(count(status="ส่งซ่อม"), 1)
        self.assertEqual(count(warranty="soon"), 1)
        self.assertEqual(count(warranty="expired"), 1)  # PC-002 จำหน่ายแล้ว ไม่นับ
        self.assertEqual(count(q="PC-00"), 3)
        self.assertEqual(count(q="สมชาย"), 1)
        self.assertEqual(count(department="แผนกศูนย์บริการ"), 1)
        self.assertEqual(count(department="แผนกบุคคล"), 1)
        self.assertEqual(count(q="บุคคล"), 1)  # ค้นหาจากชื่อแผนกได้

    def test_pagination(self):
        self.client.login(username="admin", password="pw")
        for i in range(60):
            make_asset(f"X-{i:03d}", self.pc, self.sk)
        r = self.client.get(reverse("assets:asset_list"), {"page": 2})
        self.assertEqual((r.context["page_obj"].number, len(r.context["page_obj"])), (2, 30))

    def test_dashboard_numbers(self):
        self.client.login(username="admin", password="pw")
        r = self.client.get(reverse("assets:asset_dashboard"))
        self.assertEqual(r.context["total"], 5)
        cards = {label: value for value, label, _ in r.context["kpi_cards"]}
        self.assertEqual(cards["ใช้งานอยู่"], 2)
        self.assertEqual(cards["สำรอง"], 1)
        self.assertEqual(cards["ส่งซ่อม"], 1)
        self.assertEqual(cards["จำหน่ายแล้ว"], 1)
        self.assertEqual(cards["หมดประกันแล้ว"], 1)
        self.assertEqual(cards["ประกันใกล้หมด (ภายใน 90 วัน)"], 1)
        self.assertEqual([a.asset_no for a in r.context["soon"]], ["NB-001"])

    def test_add_edit_delete(self):
        self.client.login(username="admin", password="pw")
        data = {"asset_no": " NB-100 ", "asset_type": self.nb.pk, "branch": self.sk.pk, "status": "ใช้งานอยู่",
                "brand": "Dell", "model_name": "Latitude", "serial_number": "SN1", "user_name": "สมหญิง",
                "department": self.dept_a.pk, "purchase_date": "2026-01-01", "warranty_end": "2029-01-01", "remark": ""}
        self.client.post(reverse("assets:asset_add"), data)
        a = Asset.objects.get(asset_no="NB-100")  # ตัดช่องว่างให้
        dup = self.client.post(reverse("assets:asset_add"), data)
        self.assertEqual(dup.status_code, 200)    # รหัสซ้ำ ไม่บันทึก
        self.assertEqual(Asset.objects.filter(asset_no="NB-100").count(), 1)
        bad = self.client.post(reverse("assets:asset_edit", args=[a.pk]), {**data, "asset_no": "NB-100", "warranty_end": "2025-01-01"})
        self.assertContains(bad, "วันหมดประกันต้องไม่ก่อนวันที่ซื้อ")
        self.client.post(reverse("assets:asset_edit", args=[a.pk]), {**data, "asset_no": "NB-100", "user_name": "คนใหม่"})
        a.refresh_from_db()
        self.assertEqual(a.user_name, "คนใหม่")
        self.assertContains(self.client.get(reverse("assets:asset_detail", args=[a.pk])), "คนใหม่")
        self.client.post(reverse("assets:asset_delete", args=[a.pk]))
        self.assertFalse(Asset.objects.filter(pk=a.pk).exists())

    def test_asset_type_management(self):
        self.client.login(username="admin", password="pw")
        self.client.post(reverse("assets:assettype_add"), {"name": "  เครื่องพิมพ์ "})
        t = AssetType.objects.get(name="เครื่องพิมพ์")
        self.assertEqual(self.client.post(reverse("assets:assettype_add"), {"name": "เครื่องพิมพ์"}).status_code, 200)
        self.client.post(reverse("assets:assettype_edit", args=[t.pk]), {"name": "Printer"})
        t.refresh_from_db()
        self.assertEqual(t.name, "Printer")
        counts = {x.name: x.asset_count for x in self.client.get(reverse("assets:assettype_list")).context["object_list"]}
        self.assertEqual(counts["โน้ตบุ๊ก"], 2)
        self.client.post(reverse("assets:assettype_delete", args=[t.pk]))
        self.assertFalse(AssetType.objects.filter(pk=t.pk).exists())
        r = self.client.post(reverse("assets:assettype_delete", args=[self.nb.pk]), follow=True)  # มีอุปกรณ์ใช้อยู่
        self.assertContains(r, "ลบประเภทอุปกรณ์นี้ไม่ได้")
        self.assertTrue(AssetType.objects.filter(pk=self.nb.pk).exists())

    def test_export_excel_uses_filters_and_blocks_formulas(self):
        try:
            from openpyxl import load_workbook
        except ImportError:
            self.skipTest("ต้องติดตั้ง openpyxl ก่อน (pip install openpyxl)")
        self.client.login(username="reader", password="pw")  # ผู้ดูอย่างเดียวก็ส่งออกได้
        make_asset("=1+1", self.pc, self.sk)
        r = self.client.get(reverse("assets:asset_export"), {"branch": "BDSK"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("spreadsheetml", r["Content-Type"])
        wb = load_workbook(io.BytesIO(r.content))
        ws = wb["รายการอุปกรณ์"]
        self.assertEqual(ws.max_row, 4)  # หัวตาราง + 3 อุปกรณ์ของ BDSK
        no_col = [c.value for c in ws[1]].index("รหัสทรัพย์สิน") + 1
        cells = [ws.cell(row=i, column=no_col) for i in range(2, 5)]
        formula = [c for c in cells if c.value == "=1+1"][0]
        self.assertEqual(formula.data_type, "s")  # เป็นข้อความ ไม่ใช่สูตร
        summary = {row[0].value: row[1].value for row in wb["สรุป"].iter_rows()}
        self.assertEqual(summary["จำนวนอุปกรณ์"], 3)
        self.assertEqual(summary["สาขา"], "BDSK สงขลา")

    # ---------- แผนก ----------
    def test_department_management(self):
        self.client.login(username="admin", password="pw")
        self.client.post(reverse("assets:department_add"), {"name": "  แผนกศูนย์สี "})
        d = Department.objects.get(name="แผนกศูนย์สี")
        dup = self.client.post(reverse("assets:department_add"), {"name": "แผนกศูนย์สี"})
        self.assertEqual(dup.status_code, 200)  # ชื่อซ้ำ ไม่บันทึก
        self.client.post(reverse("assets:department_edit", args=[d.pk]), {"name": "แผนกสี"})
        d.refresh_from_db()
        self.assertEqual(d.name, "แผนกสี")
        counts = {x.name: x.asset_count for x in self.client.get(reverse("assets:department_list")).context["object_list"]}
        self.assertEqual(counts["แผนกศูนย์บริการ"], 1)
        self.client.post(reverse("assets:department_delete", args=[d.pk]))
        self.assertFalse(Department.objects.filter(pk=d.pk).exists())
        r = self.client.post(reverse("assets:department_delete", args=[self.dept_a.pk]), follow=True)  # มีอุปกรณ์ใช้อยู่
        self.assertContains(r, "ลบแผนกนี้ไม่ได้")
        self.assertTrue(Department.objects.filter(pk=self.dept_a.pk).exists())

    def test_department_is_a_dropdown_on_the_asset_form(self):
        self.client.login(username="admin", password="pw")
        r = self.client.get(reverse("assets:asset_add"))
        self.assertContains(r, "แผนกศูนย์บริการ")
        self.assertContains(r, "แผนกบุคคล")
        self.assertContains(r, "— ไม่ระบุ —")

    # ---------- เชื่อมกับงานแจ้งปัญหา ----------
    def _ticket(self, asset, subject="จอเสีย"):
        cat = Category.objects.get_or_create(name="อุปกรณ์ / ฮาร์ดแวร์")[0]
        return Ticket.objects.create(branch=asset.branch, category=cat, asset=asset, subject=subject,
                                     date=date(2026, 5, 4), opened_at=time(9, 0))

    def test_ticket_history_shows_on_asset_pages(self):
        self.client.login(username="admin", password="pw")
        a = Asset.objects.get(asset_no="NB-001")
        self._ticket(a)
        self._ticket(a, "แบตเตอรี่เสื่อม")
        detail = self.client.get(reverse("assets:asset_detail", args=[a.pk]))
        self.assertContains(detail, "แบตเตอรี่เสื่อม")
        self.assertEqual(detail.context["ticket_total"], 2)
        counts = {x.asset_no: x.ticket_count for x in self.client.get(reverse("assets:asset_list")).context["page_obj"]}
        self.assertEqual((counts["NB-001"], counts["PC-001"]), (2, 0))
        top = self.client.get(reverse("assets:asset_dashboard")).context["top_repair"]
        self.assertEqual([(x.asset_no, x.ticket_count) for x in top], [("NB-001", 2)])
        tickets = self.client.get(reverse("servicedesk:ticket_list"), {"asset": a.pk})
        self.assertEqual(tickets.context["paginator"].count, 2)

    def test_asset_with_tickets_cannot_be_deleted(self):
        self.client.login(username="admin", password="pw")
        a = Asset.objects.get(asset_no="NB-001")
        self._ticket(a)
        r = self.client.post(reverse("assets:asset_delete", args=[a.pk]), follow=True)
        self.assertContains(r, "ลบอุปกรณ์นี้ไม่ได้")
        self.assertTrue(Asset.objects.filter(pk=a.pk).exists())

