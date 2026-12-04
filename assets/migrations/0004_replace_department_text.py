# ไฟล์นี้ทำอะไร: ขั้นที่ 3: ลบช่องแผนกแบบข้อความเดิม แล้วเปลี่ยนชื่อช่องใหม่ department_new ให้เป็น department
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("assets", "0003_copy_department_names"),
    ]

    operations = [
        migrations.RemoveField(model_name="asset", name="department"),
        migrations.RenameField(model_name="asset", old_name="department_new", new_name="department"),
    ]
