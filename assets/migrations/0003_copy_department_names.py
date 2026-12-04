# ไฟล์นี้ทำอะไร: ขั้นที่ 2: ย้ายชื่อแผนกที่เคยพิมพ์เป็นข้อความในอุปกรณ์เดิม ไปเป็นรายการแผนก (ข้อมูลเดิมไม่หาย)
from django.db import migrations


def copy_names(apps, schema_editor):
    Asset = apps.get_model("assets", "Asset")
    Department = apps.get_model("assets", "Department")
    for asset in Asset.objects.exclude(department=""):
        name = asset.department.strip()[:100]
        if not name:
            continue
        dept, _ = Department.objects.get_or_create(name=name)
        asset.department_new = dept
        asset.save(update_fields=["department_new"])


class Migration(migrations.Migration):

    dependencies = [
        ("assets", "0002_department"),
    ]

    operations = [
        migrations.RunPython(copy_names, migrations.RunPython.noop),
    ]
