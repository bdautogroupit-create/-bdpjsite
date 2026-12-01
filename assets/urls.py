# ไฟล์นี้ทำอะไร: กำหนด URL ของระบบทะเบียนอุปกรณ์ IT (ทุกที่อยู่ขึ้นต้นด้วย /assets/)
from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "assets"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="assets:asset_dashboard", permanent=False)),
    path("dashboard/", views.asset_dashboard, name="asset_dashboard"),          # เมนูย่อย: แดชบอร์ดอุปกรณ์
    path("items/", views.AssetList.as_view(), name="asset_list"),               # เมนูย่อย: รายการอุปกรณ์
    path("items/export/", views.export_assets, name="asset_export"),
    path("items/add/", views.AssetCreate.as_view(), name="asset_add"),
    path("items/<int:pk>/", views.AssetDetail.as_view(), name="asset_detail"),
    path("items/<int:pk>/edit/", views.AssetUpdate.as_view(), name="asset_edit"),
    path("items/<int:pk>/delete/", views.AssetDelete.as_view(), name="asset_delete"),
    # ตั้งค่า: ประเภทอุปกรณ์
    path("types/", views.AssetTypeList.as_view(), name="assettype_list"),
    path("types/add/", views.AssetTypeCreate.as_view(), name="assettype_add"),
    path("types/<int:pk>/edit/", views.AssetTypeUpdate.as_view(), name="assettype_edit"),
    path("types/<int:pk>/delete/", views.AssetTypeDelete.as_view(), name="assettype_delete"),
]
