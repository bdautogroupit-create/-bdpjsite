# ไฟล์นี้ทำอะไร: ชุดทดสอบอัตโนมัติของ servicedesk (สร้างข้อมูลทดสอบเองในโค้ด ไม่ต้องมีไฟล์ข้อมูลใดๆ) รันด้วย: python manage.py test servicedesk
import io
import os
import tempfile
from datetime import date, datetime, time

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from assets.models import Asset, AssetType

from .models import Branch, Category, Ticket
from .utils import compute_kpis


def make_ticket(branch, category, subject, day, opened, closed=None, **extra):
    return Ticket.objects.create(branch=branch, category=category, subject=subject, date=day,
                                 opened_at=opened, closed_at=closed, **extra)


class ServiceDeskTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        User.objects.create_superuser("admin", "a@example.com", "pw")
        User.objects.create_user("viewer", password="pw")

        sk = Branch.objects.create(code="BDSK", name="สงขลา")
        nr = Branch.objects.create(code="BDNR", name="นราธิวาส")
        Branch.objects.create(code="BDPL", name="พัทลุง")  # สาขาที่ไม่มีงาน
        dealer = Category.objects.create(name="Dealer Pro")
        net = Category.objects.create(name="อินเทอร์เน็ต")
        printer = Category.objects.create(name="เครื่องพิมพ์ / ถ่ายเอกสาร")

        # ใช้เวลา 10, 30, 60, 20 นาที และงานสุดท้ายยังไม่มีเวลาปิด
        make_ticket(sk, dealer, "ระบบ Dealer Pro Error", date(2026, 5, 4), time(10, 0), time(10, 10))
        make_ticket(sk, dealer, "Dealer Pro ใช้งานไม่ได้", date(2026, 5, 5), time(10, 0), time(10, 30))
        make_ticket(sk, net, "internet ช้ามาก", date(2026, 5, 6), time(9, 0), time(10, 0))
        make_ticket(nr, net, "internet ใช้งานไม่ได้", date(2026, 5, 7), time(9, 0), time(9, 20))
        make_ticket(nr, printer, "พิมพ์ไม่ออก", date(2026, 5, 8), time(9, 0))

    def test_kpis(self):
        k = compute_kpis(list(Ticket.objects.select_related("branch")))
        self.assertEqual(k["total"], 5)
        self.assertEqual(k["branches"], 2)
        self.assertEqual(k["median"], 25)      # (20 + 30) / 2
        self.assertEqual(k["mean"], 30)        # (10 + 30 + 60 + 20) / 4
        self.assertEqual(k["within30"], 75)    # 3 จาก 4 งานที่มีเวลาปิด
        self.assertEqual(k["longest"], 60)
        self.assertEqual(k["no_time"], 1)

    def test_pages_need_login(self):
        for name in ("home", "dashboard", "ticket_list"):
            r = self.client.get(reverse(f"servicedesk:{name}"))
            self.assertEqual(r.status_code, 302)
            self.assertIn("/accounts/login/", r["Location"])

    def test_home_shows_welcome_and_menu(self):
        self.client.login(username="viewer", password="pw")
        r = self.client.get(reverse("servicedesk:home"))
        self.assertContains(r, "ยินดีต้อนรับเข้าสู่ระบบ Computer Support")
        for label in ("แจ้งปัญหาในการใช้งาน", "แดชบอร์ด", "แจ้งปัญหาการใช้งาน"):
            self.assertContains(r, label)

    def test_menu_highlights_current_page(self):
        self.client.login(username="viewer", password="pw")
        for name in ("dashboard", "ticket_list"):
            r = self.client.get(reverse(f"servicedesk:{name}"))
            self.assertContains(r, 'nav-sub on', count=1)  # เมนูย่อยที่กำลังเปิดอยู่ มีเมนูเดียว

    def test_dashboard_filter_by_branch(self):
        self.client.login(username="admin", password="pw")
        r = self.client.get(reverse("servicedesk:dashboard"), {"branch": "BDSK"})
        self.assertEqual(r.context["kpi"]["total"], 3)

    def test_dashboard_works_with_empty_database(self):
        Ticket.objects.all().delete()
        self.client.login(username="admin", password="pw")
        self.assertEqual(self.client.get(reverse("servicedesk:dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("servicedesk:ticket_list")).status_code, 200)

    def test_ticket_list_filter_search_and_pagination(self):
        self.client.login(username="admin", password="pw")
        url = reverse("servicedesk:ticket_list")
        self.assertEqual(self.client.get(url).context["paginator"].count, 5)
        self.assertEqual(self.client.get(url, {"branch": "BDSK"}).context["paginator"].count, 3)
        self.assertEqual(self.client.get(url, {"q": "Dealer"}).context["paginator"].count, 2)
        branch, cat = Branch.objects.get(code="BDSK"), Category.objects.first()
        for i in range(60):
            make_ticket(branch, cat, f"x{i}", date(2026, 5, 1), time(9, 0))
        r = self.client.get(url, {"page": 2})  # รวม 65 งาน หน้าละ 30
        self.assertEqual(r.context["page_obj"].number, 2)
        self.assertEqual(len(r.context["page_obj"]), 30)

    def test_viewer_is_read_only(self):
        self.client.login(username="viewer", password="pw")
        r = self.client.get(reverse("servicedesk:ticket_list"))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "เพิ่มงานใหม่")
        self.assertEqual(self.client.get(reverse("servicedesk:ticket_add")).status_code, 403)

    def test_admin_can_add_edit_delete(self):
        self.client.login(username="admin", password="pw")
        data = {"branch": Branch.objects.get(code="BDPL").pk, "date": "2026-05-21", "subject": "ทดสอบ",
                "requester": "", "category": Category.objects.first().pk, "opened_at": "10:00", "closed_date": "",
                "closed_at": "10:30", "solution": "", "status": "เรียบร้อย", "remark": ""}
        self.client.post(reverse("servicedesk:ticket_add"), data)
        t = Ticket.objects.get(subject="ทดสอบ")
        self.assertEqual(t.duration_minutes, 30)
        self.assertEqual(t.closed_date, date(2026, 5, 21))  # ไม่ระบุวันที่ปิด = วันเดียวกับวันที่เปิด
        self.client.post(reverse("servicedesk:ticket_edit", args=[t.pk]), {**data, "closed_at": "11:00"})
        t.refresh_from_db()
        self.assertEqual(t.duration_minutes, 60)
        bad = self.client.post(reverse("servicedesk:ticket_edit", args=[t.pk]), {**data, "closed_at": "09:00"})
        self.assertContains(bad, "วันที่และเวลาที่ปิดต้องไม่ก่อนวันที่และเวลาที่เปิด")
        self.client.post(reverse("servicedesk:ticket_delete", args=[t.pk]))
        self.assertFalse(Ticket.objects.filter(pk=t.pk).exists())

    # ---------- ส่งออก Excel ----------
    def _export(self, params=None):
        try:
            from openpyxl import load_workbook
        except ImportError:
            self.skipTest("ต้องติดตั้ง openpyxl ก่อน (pip install openpyxl)")
        r = self.client.get(reverse("servicedesk:ticket_export"), params or {})
        self.assertEqual(r.status_code, 200)
        self.assertIn("spreadsheetml", r["Content-Type"])
        self.assertIn(".xlsx", r["Content-Disposition"])
        return load_workbook(io.BytesIO(r.content))

    def test_export_needs_login(self):
        r = self.client.get(reverse("servicedesk:ticket_export"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r["Location"])

    def test_export_excel_uses_the_same_filters_as_the_list(self):
        self.client.login(username="viewer", password="pw")  # ผู้ดูอย่างเดียวก็ส่งออกได้
        ws = self._export({"branch": "BDSK"})["รายการงาน"]
        self.assertEqual(ws.max_row, 4)  # หัวตาราง + 3 งานของ BDSK
        headers = [c.value for c in ws[1]]
        self.assertEqual(ws.cell(row=2, column=headers.index("เรื่อง") + 1).value, "internet ช้ามาก")  # ใหม่สุดก่อน
        self.assertEqual(ws.cell(row=2, column=headers.index("เวลาที่ใช้ (นาที)") + 1).value, 60)
        summary = {r[0].value: r[1].value for r in self._export({"branch": "BDSK"})["สรุป"].iter_rows()}
        self.assertEqual(summary["จำนวนงาน"], 3)
        self.assertEqual(summary["สาขา"], "BDSK สงขลา")

    def test_export_exports_all_pages_not_just_the_visible_page(self):
        self.client.login(username="admin", password="pw")
        branch, cat = Branch.objects.get(code="BDSK"), Category.objects.first()
        for i in range(60):
            make_ticket(branch, cat, f"x{i}", date(2026, 5, 1), time(9, 0))
        ws = self._export({"page": 2})["รายการงาน"]
        self.assertEqual(ws.max_row, 66)  # หัวตาราง + 65 งาน (ไม่ใช่แค่ 30 งานของหน้า 2)

    def test_export_does_not_turn_text_into_a_formula(self):
        self.client.login(username="admin", password="pw")
        make_ticket(Branch.objects.first(), Category.objects.first(), "=1+1", date(2026, 5, 9), time(9, 0))
        ws = self._export({"q": "=1+1"})["รายการงาน"]
        cell = ws.cell(row=2, column=[c.value for c in ws[1]].index("เรื่อง") + 1)
        self.assertEqual(cell.value, "=1+1")
        self.assertEqual(cell.data_type, "s")  # เป็นข้อความ ไม่ใช่สูตร

    def test_list_page_has_export_button_with_current_filters(self):
        self.client.login(username="viewer", password="pw")
        r = self.client.get(reverse("servicedesk:ticket_list"), {"branch": "BDSK"})
        self.assertContains(r, "ส่งออก Excel")
        self.assertContains(r, "export/?branch=BDSK")

    def test_cross_day_duration(self):
        t = Ticket.objects.create(branch=Branch.objects.first(), category=Category.objects.first(),
                                  subject="ข้ามวัน", date=date(2026, 5, 1), opened_at=time(10, 0),
                                  closed_date=date(2026, 5, 2), closed_at=time(9, 0))
        self.assertEqual(t.duration_minutes, 1380)
        self.assertTrue(t.carried_over)

    # ---------- เชื่อมอุปกรณ์กับงานแจ้งปัญหา ----------
    def _asset(self, no="NB-001", branch_code="BDSK", status="ใช้งานอยู่"):
        atype = AssetType.objects.get_or_create(name="โน้ตบุ๊ก")[0]
        return Asset.objects.create(asset_no=no, asset_type=atype, status=status,
                                    branch=Branch.objects.get(code=branch_code))

    def _ticket_data(self, **over):
        data = {"branch": Branch.objects.get(code="BDSK").pk, "category": Category.objects.first().pk, "asset": "",
                "subject": "ทดสอบอุปกรณ์", "requester": "", "status": "เรียบร้อย", "date": "2026-05-21",
                "opened_at": "10:00", "closed_date": "", "closed_at": "10:30", "solution": "", "remark": ""}
        data.update(over)
        return data

    def test_ticket_can_be_linked_to_an_asset(self):
        self.client.login(username="admin", password="pw")
        asset = self._asset()
        self.client.post(reverse("servicedesk:ticket_add"), self._ticket_data(asset=asset.pk))
        t = Ticket.objects.get(subject="ทดสอบอุปกรณ์")
        self.assertEqual(t.asset, asset)
        r = self.client.get(reverse("servicedesk:ticket_list"), {"asset": asset.pk})
        self.assertEqual(r.context["paginator"].count, 1)
        self.assertEqual(r.context["asset_filter"], asset)
        self.assertContains(self.client.get(reverse("servicedesk:ticket_detail", args=[t.pk])), "NB-001")

    def test_asset_is_optional(self):
        self.client.login(username="admin", password="pw")
        self.client.post(reverse("servicedesk:ticket_add"), self._ticket_data())
        self.assertIsNone(Ticket.objects.get(subject="ทดสอบอุปกรณ์").asset)

    def test_asset_must_belong_to_the_selected_branch(self):
        self.client.login(username="admin", password="pw")
        asset = self._asset(branch_code="BDNR")
        r = self.client.post(reverse("servicedesk:ticket_add"), self._ticket_data(asset=asset.pk))
        self.assertContains(r, "ไม่ตรงกับสาขาที่เลือก")
        self.assertFalse(Ticket.objects.filter(subject="ทดสอบอุปกรณ์").exists())

    def test_disposed_assets_are_not_offered_on_the_ticket_form(self):
        self.client.login(username="admin", password="pw")
        self._asset(no="LIVE-1")
        self._asset(no="OLD-9", status="จำหน่ายแล้ว")
        r = self.client.get(reverse("servicedesk:ticket_add"))
        self.assertContains(r, "LIVE-1")
        self.assertNotContains(r, "OLD-9")

    def test_export_has_asset_column(self):
        self.client.login(username="admin", password="pw")
        ws = self._export()["รายการงาน"]
        self.assertIn("อุปกรณ์", [c.value for c in ws[1]])


class ImportCommandTests(TestCase):
    def test_requires_a_file(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command("import_servicedesk")

    def test_import_from_excel_is_idempotent_and_converts_buddhist_year(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("ต้องติดตั้ง openpyxl ก่อน (pip install openpyxl)")
        with tempfile.TemporaryDirectory() as tmp:
            bpath, tpath = os.path.join(tmp, "branches.xlsx"), os.path.join(tmp, "tickets.xlsx")
            wb = Workbook()
            wb.active.append(["id", "DealerName"])
            wb.active.append(["BDSK", "บริษัท บีดี ออโต้ สงขลา จำกัด (สำนักงานใหญ่)"])
            wb.save(bpath)
            wb = Workbook()
            ws = wb.active
            ws.append(["รายงาน Service Desk"])  # แถวชื่อเรื่อง (แถวหัวตารางอยู่แถวที่ 2)
            ws.append(["ลำดับ", "สาขา", "เรื่อง", "ผู้ขอ", "วันที่", "เวลาเปิด", "เวลาเสร็จ",
                       "วิธีแก้ไขปัญหา", "สถานะ", "หมายเหตุ"])
            ws.append([1, "BDSK", "ระบบ Dealer Pro Error", "ผู้ทดสอบ", datetime(2569, 5, 4), time(10, 0),
                       time(10, 30), "รีสตาร์ทเครื่อง", "เรียบร้อย", None])
            wb.save(tpath)
            for _ in range(2):  # รันซ้ำต้องไม่เกิดรายการซ้ำ
                call_command("import_servicedesk", branches_excel=bpath, excel=tpath, verbosity=0)
        t = Ticket.objects.get()
        self.assertEqual(t.date, date(2026, 5, 4))  # พ.ศ. 2569 -> ค.ศ. 2026
        self.assertEqual(t.duration_minutes, 30)
        self.assertEqual(t.category.name, "Dealer Pro")
        self.assertEqual(t.branch.name, "สงขลา")


class SettingsTests(TestCase):
    """หน้าตั้งค่า: จัดการสาขาและหมวดปัญหา"""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        User.objects.create_superuser("admin", "a@example.com", "pw")
        User.objects.create_user("nobody", password="pw")  # ไม่มีสิทธิ์ใดๆ
        reader = User.objects.create_user("reader", password="pw")  # ดูสาขาได้อย่างเดียว
        reader.user_permissions.add(Permission.objects.get(codename="view_branch"))
        cls.used_branch = Branch.objects.create(code="BDSK", name="สงขลา")
        cls.free_branch = Branch.objects.create(code="BDPL", name="พัทลุง")
        cls.used_cat = Category.objects.create(name="Dealer Pro")
        cls.free_cat = Category.objects.create(name="ว่าง")
        make_ticket(cls.used_branch, cls.used_cat, "ทดสอบ", date(2026, 5, 4), time(9, 0))

    def test_needs_login_and_permission(self):
        url = reverse("servicedesk:branch_list")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.login(username="nobody", password="pw")
        for name in ("branch_list", "branch_add", "category_list", "category_add"):
            self.assertEqual(self.client.get(reverse(f"servicedesk:{name}")).status_code, 403)

    def test_read_only_user_sees_only_what_permission_allows(self):
        self.client.login(username="reader", password="pw")
        r = self.client.get(reverse("servicedesk:branch_list"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "จัดการสาขา")
        self.assertNotContains(r, "จัดการหมวดปัญหา")  # ไม่มีสิทธิ์ดูหมวดปัญหา เมนูไม่แสดง
        self.assertNotContains(r, "เพิ่มสาขา")        # ไม่มีสิทธิ์เพิ่ม ปุ่มไม่แสดง
        self.assertEqual(self.client.get(reverse("servicedesk:branch_add")).status_code, 403)
        self.assertEqual(self.client.get(reverse("servicedesk:category_list")).status_code, 403)

    def test_lists_show_ticket_counts(self):
        self.client.login(username="admin", password="pw")
        counts = {b.code: b.ticket_count for b in self.client.get(reverse("servicedesk:branch_list")).context["object_list"]}
        self.assertEqual(counts, {"BDSK": 1, "BDPL": 0})
        counts = {c.name: c.ticket_count for c in self.client.get(reverse("servicedesk:category_list")).context["object_list"]}
        self.assertEqual(counts, {"Dealer Pro": 1, "ว่าง": 0})

    def test_branch_add_edit_delete(self):
        self.client.login(username="admin", password="pw")
        self.client.post(reverse("servicedesk:branch_add"), {"code": " bdxx ", "name": "ทดสอบ", "company_name": ""})
        b = Branch.objects.get(code="BDXX")  # ตัดช่องว่างและแปลงเป็นตัวพิมพ์ใหญ่
        dup = self.client.post(reverse("servicedesk:branch_add"), {"code": "bdxx", "name": "ซ้ำ", "company_name": ""})
        self.assertEqual(dup.status_code, 200)  # รหัสซ้ำ ฟอร์มแสดงข้อผิดพลาด ไม่บันทึก
        self.assertEqual(Branch.objects.filter(code="BDXX").count(), 1)
        self.client.post(reverse("servicedesk:branch_edit", args=[b.pk]), {"code": "BDXX", "name": "ชื่อใหม่", "company_name": "บริษัท"})
        b.refresh_from_db()
        self.assertEqual((b.name, b.company_name), ("ชื่อใหม่", "บริษัท"))
        self.client.post(reverse("servicedesk:branch_delete", args=[b.pk]))
        self.assertFalse(Branch.objects.filter(pk=b.pk).exists())

    def test_branch_with_tickets_cannot_be_deleted(self):
        self.client.login(username="admin", password="pw")
        url = reverse("servicedesk:branch_delete", args=[self.used_branch.pk])
        self.assertContains(self.client.get(url), "ลบไม่ได้")
        r = self.client.post(url, follow=True)
        self.assertContains(r, "ลบสาขานี้ไม่ได้")
        self.assertTrue(Branch.objects.filter(pk=self.used_branch.pk).exists())

    def test_category_add_edit_delete(self):
        self.client.login(username="admin", password="pw")
        self.client.post(reverse("servicedesk:category_add"), {"name": "  เครือข่าย  "})
        c = Category.objects.get(name="เครือข่าย")
        dup = self.client.post(reverse("servicedesk:category_add"), {"name": "เครือข่าย"})
        self.assertEqual(dup.status_code, 200)
        self.client.post(reverse("servicedesk:category_edit", args=[c.pk]), {"name": "Network"})
        c.refresh_from_db()
        self.assertEqual(c.name, "Network")
        self.client.post(reverse("servicedesk:category_delete", args=[c.pk]))
        self.assertFalse(Category.objects.filter(pk=c.pk).exists())

    def test_category_with_tickets_cannot_be_deleted(self):
        self.client.login(username="admin", password="pw")
        r = self.client.post(reverse("servicedesk:category_delete", args=[self.used_cat.pk]), follow=True)
        self.assertContains(r, "ลบหมวดปัญหานี้ไม่ได้")
        self.assertTrue(Category.objects.filter(pk=self.used_cat.pk).exists())
