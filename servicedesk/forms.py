# ไฟล์นี้ทำอะไร: ฟอร์มเพิ่ม/แก้ไขงาน พร้อมตรวจวันที่และเวลาเปิด-ปิดให้สัมพันธ์กัน
from datetime import datetime

from django import forms
from django.db.models import Q

from .models import Branch, Category, Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["branch", "category", "asset", "subject", "requester", "status",
                  "date", "opened_at", "closed_date", "closed_at", "solution", "remark"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "closed_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "opened_at": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "closed_at": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "solution": forms.Textarea(attrs={"rows": 3}),
            "remark": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from assets.models import Asset  # นำเข้าตอนใช้งาน เพื่อไม่ให้สองแอปผูกกันตั้งแต่โหลดโมดูล
        # แสดงเฉพาะอุปกรณ์ที่ยังไม่จำหน่าย (ยกเว้นเครื่องที่งานนี้เลือกไว้เดิม จะได้แก้ไขงานเก่าได้)
        queryset = (Asset.objects.select_related("branch", "asset_type")
                    .filter(~Q(status=Asset.Status.DISPOSED) | Q(pk=self.instance.asset_id))
                    .order_by("branch__code", "asset_no"))
        field = self.fields["asset"]
        field.queryset = queryset
        field.empty_label = "— ไม่เกี่ยวกับอุปกรณ์ในทะเบียน —"
        field.label_from_instance = lambda a: f"{a.branch.code} | {a.asset_no} | {a.asset_type} {a.brand} {a.model_name}".strip()

    def clean(self):
        data = super().clean()
        asset, branch = data.get("asset"), data.get("branch")
        if asset and branch and asset.branch_id != branch.id:
            self.add_error("asset", f"อุปกรณ์นี้อยู่สาขา {asset.branch.code} ไม่ตรงกับสาขาที่เลือก")
        d, o = data.get("date"), data.get("opened_at")
        cd, ct = data.get("closed_date"), data.get("closed_at")
        if cd and not ct:
            self.add_error("closed_at", "กรอกเวลาที่ปิดด้วย เมื่อระบุวันที่ปิด")
        elif ct and not cd and d:
            data["closed_date"] = cd = d  # ไม่ระบุวันที่ปิด = ปิดในวันเดียวกับวันที่เปิด
        if d and o and cd and ct and datetime.combine(cd, ct) < datetime.combine(d, o):
            self.add_error("closed_at", "วันที่และเวลาที่ปิดต้องไม่ก่อนวันที่และเวลาที่เปิด")
        return data


class BranchForm(forms.ModelForm):
    """ฟอร์มเพิ่ม/แก้ไขสาขา (หน้าตั้งค่า)"""

    class Meta:
        model = Branch
        fields = ["code", "name", "company_name"]

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()  # BDSK ตัวพิมพ์ใหญ่เสมอ


class CategoryForm(forms.ModelForm):
    """ฟอร์มเพิ่ม/แก้ไขหมวดปัญหา (หน้าตั้งค่า)"""

    class Meta:
        model = Category
        fields = ["name"]
        labels = {"name": "ชื่อหมวดปัญหา"}

    def clean_name(self):
        return self.cleaned_data["name"].strip()

