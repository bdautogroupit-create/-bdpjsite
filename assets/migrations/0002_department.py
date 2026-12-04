# ไฟล์นี้ทำอะไร: ขั้นที่ 1 ของการเปลี่ยน "แผนก" จากข้อความเป็นตัวเลือก: สร้างตารางแผนก + ช่องใหม่ department_new (ยังว่าง)
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("assets", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Department",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, unique=True, verbose_name="แผนก")),
            ],
            options={
                "verbose_name": "แผนก",
                "verbose_name_plural": "แผนก",
                "ordering": ["name"],
            },
        ),
        migrations.AddField(
            model_name="asset",
            name="department_new",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    related_name="assets", to="assets.department", verbose_name="แผนก"),
        ),
    ]
