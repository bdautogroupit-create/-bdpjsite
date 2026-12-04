# ไฟล์นี้ทำอะไร: สร้างไฟล์ Excel (.xlsx) ของรายการอุปกรณ์ สำหรับปุ่ม "ส่งออก Excel" (ต้องติดตั้ง openpyxl)
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from servicedesk.templatetags.thai import thai_date

COLUMNS = [
    ("ลำดับ", 7), ("รหัสทรัพย์สิน", 20), ("ประเภท", 20), ("สาขา", 26), ("ยี่ห้อ", 16), ("รุ่น", 20),
    ("Serial Number", 22), ("ผู้ใช้งาน / ผู้รับผิดชอบ", 22), ("แผนก", 16), ("สถานะ", 14),
    ("วันที่ซื้อ", 15), ("วันหมดประกัน", 15), ("สถานะประกัน", 16), ("หมายเหตุ", 32),
]
HEADER_FILL = PatternFill("solid", fgColor="1F6F5C")


def _protect_text(ws):
    """ข้อความที่ขึ้นต้นด้วย "=" ต้องเป็นข้อความธรรมดา ไม่ให้ Excel ตีความเป็นสูตร"""
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("="):
                cell.data_type = "s"


def build_assets_workbook(assets, conditions, exported_by, now):
    """assets: รายการอุปกรณ์ที่เรียงแล้ว | conditions: [(ชื่อเงื่อนไข, ค่า)] | now: เวลาที่ส่งออก"""
    assets = list(assets)
    wb = Workbook()

    ws = wb.active
    ws.title = "รายการอุปกรณ์"
    ws.append([name for name, _ in COLUMNS])
    for i, a in enumerate(assets, 1):
        ws.append([
            i, a.asset_no, a.asset_type.name, str(a.branch), a.brand, a.model_name, a.serial_number,
            a.user_name, a.department.name if a.department else "", a.status,
            thai_date(a.purchase_date) if a.purchase_date else "",
            thai_date(a.warranty_end) if a.warranty_end else "",
            a.warranty_state, a.remark,
        ])
    for col, (_, width) in enumerate(COLUMNS, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{len(assets) + 1}"
    _protect_text(ws)

    by_status = Counter(a.status for a in assets)
    live = [a for a in assets if a.status != "จำหน่ายแล้ว"]
    sm = wb.create_sheet("สรุป")
    rows = [
        ("รายงานทะเบียนอุปกรณ์ IT", None),
        ("ส่งออกเมื่อ", f"{thai_date(now.date())} เวลา {now:%H:%M} น."),
        ("ส่งออกโดย", exported_by),
        (None, None),
        ("เงื่อนไขที่กรอง", None),
        *conditions,
        (None, None),
        ("ผลสรุปของรายการที่ส่งออก", None),
        ("จำนวนอุปกรณ์", len(assets)),
        *[(f"สถานะ: {s}", by_status.get(s, 0)) for s in ("ใช้งานอยู่", "สำรอง", "ส่งซ่อม", "จำหน่ายแล้ว")],
        ("ประกันใกล้หมด (ไม่รวมที่จำหน่ายแล้ว)", sum(1 for a in live if a.warranty_state == "ใกล้หมดประกัน")),
        ("หมดประกันแล้ว (ไม่รวมที่จำหน่ายแล้ว)", sum(1 for a in live if a.warranty_state == "หมดประกันแล้ว")),
    ]
    for r in rows:
        sm.append(list(r))
        if r[0] is not None and r[1] is None:
            sm.cell(row=sm.max_row, column=1).font = Font(bold=True)
    sm.column_dimensions["A"].width = 42
    sm.column_dimensions["B"].width = 38
    for row in sm.iter_rows():
        row[0].alignment = Alignment(vertical="top")
        if len(row) > 1:
            row[1].alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    _protect_text(sm)
    return wb
