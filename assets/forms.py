# ไฟล์นี้ทำอะไร: ฟอร์มเพิ่ม/แก้ไขอุปกรณ์ และประเภทอุปกรณ์
from django import forms

from .models import Asset, AssetType, Department


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = ["asset_no", "asset_type", "branch", "status", "brand", "model_name", "serial_number",
                  "user_name", "department", "purchase_date", "warranty_end", "remark"]
        widgets = {
            "purchase_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "warranty_end": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "remark": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["department"].empty_label = "— ไม่ระบุ —"

    def clean_asset_no(self):
        return self.cleaned_data["asset_no"].strip()

    def clean(self):
        data = super().clean()
        bought, warranty = data.get("purchase_date"), data.get("warranty_end")
        if bought and warranty and warranty < bought:
            self.add_error("warranty_end", "วันหมดประกันต้องไม่ก่อนวันที่ซื้อ")
        return data


class AssetTypeForm(forms.ModelForm):
    class Meta:
        model = AssetType
        fields = ["name"]
        labels = {"name": "ชื่อประเภทอุปกรณ์"}

    def clean_name(self):
        return self.cleaned_data["name"].strip()


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name"]
        labels = {"name": "ชื่อแผนก"}

    def clean_name(self):
        return self.cleaned_data["name"].strip()

