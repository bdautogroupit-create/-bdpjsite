# ไฟล์นี้ทำอะไร: ตรรกะของทุกหน้าในระบบทะเบียนอุปกรณ์ IT: แดชบอร์ด, รายการ, เพิ่ม-แก้ไข-ดู-ลบ, ส่งออก Excel, จัดการประเภทอุปกรณ์
from collections import Counter
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import urlencode
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from servicedesk.models import Branch
from servicedesk.views import page_links  # ตัวช่วยทำเลขหน้า ใช้ร่วมกับระบบแจ้งปัญหา

from .forms import AssetForm, AssetTypeForm
from .models import Asset, AssetType
from .utils import WARRANTY_SOON_DAYS

LIST_URL = reverse_lazy("assets:asset_list")


# ======================================================================
# 1) ตัวกรองรายการอุปกรณ์ (ใช้ร่วมกันทั้งหน้ารายการ แดชบอร์ด และปุ่มส่งออก Excel)
# ======================================================================
FILTER_KEYS = ("q", "branch", "type", "status", "warranty")


def filter_assets(request):
    """อุปกรณ์ที่ตรงกับตัวกรองใน URL: คำค้น / สาขา / ประเภท / สถานะ / ประกัน (soon = ใกล้หมด, expired = หมดแล้ว)"""
    qs = Asset.objects.select_related("branch", "asset_type").order_by("branch__code", "asset_no")
    g = request.GET
    if g.get("branch"):
        qs = qs.filter(branch__code=g["branch"])
    if g.get("type"):
        qs = qs.filter(asset_type__name=g["type"])
    if g.get("status"):
        qs = qs.filter(status=g["status"])
    today = timezone.localdate()
    if g.get("warranty") == "expired":
        qs = qs.filter(warranty_end__lt=today).exclude(status=Asset.Status.DISPOSED)
    elif g.get("warranty") == "soon":
        qs = qs.filter(warranty_end__gte=today, warranty_end__lte=today + timedelta(days=WARRANTY_SOON_DAYS))
        qs = qs.exclude(status=Asset.Status.DISPOSED)
    q = g.get("q", "").strip()
    if q:
        qs = qs.filter(Q(asset_no__icontains=q) | Q(brand__icontains=q) | Q(model_name__icontains=q)
                       | Q(serial_number__icontains=q) | Q(user_name__icontains=q) | Q(department__icontains=q))
    return qs


# ======================================================================
# 2) แดชบอร์ดอุปกรณ์
# ======================================================================
def _bars(items, key):
    """items: [(ป้ายชื่อ, ค่าที่ใช้กรอง, จำนวน)] -> แท่งกราฟที่คลิกแล้วไปหน้ารายการ (กรองด้วย key=ค่า)"""
    mx = max([n for _, _, n in items] + [1])
    return [{"label": label, "count": n, "pct": round(n / mx * 100),
             "url": f"{reverse('assets:asset_list')}?{urlencode({key: value})}"} for label, value, n in items]


@login_required
@permission_required("assets.view_asset", raise_exception=True)
def asset_dashboard(request):
    list_url = reverse("assets:asset_list")
    assets = list(Asset.objects.select_related("branch", "asset_type"))
    live = [a for a in assets if a.status != Asset.Status.DISPOSED]  # ไม่นับที่จำหน่ายแล้วในกราฟและประกัน
    soon = sorted((a for a in live if a.warranty_state == "ใกล้หมดประกัน"), key=lambda a: a.warranty_end)
    expired = [a for a in live if a.warranty_state == "หมดประกันแล้ว"]
    by_status = Counter(a.status for a in assets)
    by_type = Counter(a.asset_type.name for a in live)
    by_branch = Counter(a.branch.code for a in live)

    type_items = sorted(((t.name, t.name, by_type.get(t.name, 0)) for t in AssetType.objects.all()),
                        key=lambda x: (-x[2], x[0]))
    branch_items = sorted(((str(b), b.code, by_branch.get(b.code, 0)) for b in Branch.objects.all()),
                          key=lambda x: (-x[2], x[1]))
    status_items = [(label, value, by_status.get(value, 0)) for value, label in Asset.Status.choices]

    status_url = lambda value: f"{list_url}?{urlencode({'status': value})}"
    kpi_cards = [
        (by_status.get(Asset.Status.IN_USE, 0), "ใช้งานอยู่", status_url(Asset.Status.IN_USE)),
        (by_status.get(Asset.Status.SPARE, 0), "สำรอง", status_url(Asset.Status.SPARE)),
        (by_status.get(Asset.Status.REPAIR, 0), "ส่งซ่อม", status_url(Asset.Status.REPAIR)),
        (len(soon), f"ประกันใกล้หมด (ภายใน {WARRANTY_SOON_DAYS} วัน)", f"{list_url}?warranty=soon"),
        (len(expired), "หมดประกันแล้ว", f"{list_url}?warranty=expired"),
        (by_status.get(Asset.Status.DISPOSED, 0), "จำหน่ายแล้ว", status_url(Asset.Status.DISPOSED)),
    ]
    return render(request, "assets/dashboard.html", {
        "total": len(assets), "kpi_cards": kpi_cards,
        "type_bars": _bars(type_items, "type"), "branch_bars": _bars(branch_items, "branch"),
        "status_bars": _bars(status_items, "status"), "soon": soon[:10], "soon_total": len(soon),
        "soon_days": WARRANTY_SOON_DAYS,
    })


# ======================================================================
# 3) รายการอุปกรณ์ และ เพิ่ม-แก้ไข-ดูรายละเอียด-ลบ
# ======================================================================
class AssetList(PermissionRequiredMixin, ListView):
    """รายการอุปกรณ์: ค้นหา + กรอง แบ่งหน้าละ 30 รายการ"""
    permission_required = "assets.view_asset"
    template_name = "assets/asset_list.html"
    paginate_by = 30

    def get_queryset(self):
        return filter_assets(self.request)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        ctx.update({
            "branches": Branch.objects.all(),
            "types": AssetType.objects.all(),
            "statuses": Asset.Status.choices,
            "f": {k: g.get(k, "") for k in FILTER_KEYS},
            "has_filter": any(g.get(k) for k in FILTER_KEYS),
            "total": ctx["paginator"].count,
            "export_qs": urlencode({k: g[k] for k in FILTER_KEYS if g.get(k)}),  # ส่งตัวกรองเดียวกันให้ปุ่มส่งออก
        })
        ctx["pages"], ctx["prev_url"], ctx["next_url"] = page_links(self.request, ctx["page_obj"])
        return ctx


class AssetDetail(PermissionRequiredMixin, DetailView):
    permission_required = "assets.view_asset"
    queryset = Asset.objects.select_related("branch", "asset_type")
    template_name = "assets/asset_detail.html"


class AssetCreate(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = Asset
    form_class = AssetForm
    template_name = "assets/asset_form.html"
    permission_required = "assets.add_asset"
    success_url = LIST_URL
    success_message = "เพิ่มอุปกรณ์เรียบร้อยแล้ว"


class AssetUpdate(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Asset
    form_class = AssetForm
    template_name = "assets/asset_form.html"
    permission_required = "assets.change_asset"
    success_url = LIST_URL
    success_message = "บันทึกการแก้ไขเรียบร้อยแล้ว"


class AssetDelete(PermissionRequiredMixin, DeleteView):
    model = Asset
    template_name = "assets/asset_confirm_delete.html"
    permission_required = "assets.delete_asset"
    success_url = LIST_URL

    def form_valid(self, form):
        messages.success(self.request, "ลบอุปกรณ์เรียบร้อยแล้ว")
        return super().form_valid(form)


@login_required
@permission_required("assets.view_asset", raise_exception=True)
def export_assets(request):
    """ปุ่ม "ส่งออก Excel": ส่งออกอุปกรณ์ที่กรองอยู่ทั้งหมด (ไม่ใช่แค่หน้าที่เห็น) เป็นไฟล์ .xlsx"""
    try:
        from .exports import build_assets_workbook
    except ImportError:
        messages.error(request, "ส่งออก Excel ไม่ได้ เพราะยังไม่ได้ติดตั้ง openpyxl (เพิ่มบรรทัด openpyxl ใน requirements.txt)")
        return redirect("assets:asset_list")

    g = request.GET
    branch = Branch.objects.filter(code=g["branch"]).first() if g.get("branch") else None
    warranty_labels = {"soon": f"ใกล้หมดประกัน (ภายใน {WARRANTY_SOON_DAYS} วัน)", "expired": "หมดประกันแล้ว"}
    conditions = [
        ("คำค้น", g.get("q", "").strip() or "ทั้งหมด"),
        ("สาขา", str(branch) if branch else (g.get("branch") or "ทุกสาขา")),
        ("ประเภท", g.get("type") or "ทุกประเภท"),
        ("สถานะ", g.get("status") or "ทุกสถานะ"),
        ("ประกัน", warranty_labels.get(g.get("warranty"), "ทั้งหมด")),
    ]
    now = timezone.localtime()
    wb = build_assets_workbook(filter_assets(request), conditions, request.user.get_username(), now)
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="it_assets_{now:%Y%m%d_%H%M}.xlsx"'
    wb.save(response)
    return response


# ======================================================================
# 4) ตั้งค่า: จัดการประเภทอุปกรณ์ (ไม่ต้องเข้า /admin/)
# ======================================================================
TYPE_LIST_URL = reverse_lazy("assets:assettype_list")


class AssetTypeList(PermissionRequiredMixin, ListView):
    permission_required = "assets.view_assettype"
    template_name = "assets/type_list.html"

    def get_queryset(self):
        return AssetType.objects.annotate(asset_count=Count("assets")).order_by("name")  # จำนวนอุปกรณ์ของแต่ละประเภท


class AssetTypeCreate(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = AssetType
    form_class = AssetTypeForm
    template_name = "servicedesk/settings_form.html"  # ใช้ฟอร์มตั้งค่ากลางร่วมกับสาขา/หมวดปัญหา
    permission_required = "assets.add_assettype"
    success_url = TYPE_LIST_URL
    success_message = "เพิ่มประเภทอุปกรณ์เรียบร้อยแล้ว"
    extra_context = {"title": "ประเภทอุปกรณ์", "list_url": TYPE_LIST_URL}


class AssetTypeUpdate(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = AssetType
    form_class = AssetTypeForm
    template_name = "servicedesk/settings_form.html"
    permission_required = "assets.change_assettype"
    success_url = TYPE_LIST_URL
    success_message = "บันทึกการแก้ไขเรียบร้อยแล้ว"
    extra_context = {"title": "ประเภทอุปกรณ์", "list_url": TYPE_LIST_URL}


class AssetTypeDelete(PermissionRequiredMixin, DeleteView):
    """ลบได้เฉพาะประเภทที่ไม่มีอุปกรณ์ใช้อยู่"""
    model = AssetType
    template_name = "assets/type_confirm_delete.html"
    permission_required = "assets.delete_assettype"
    success_url = TYPE_LIST_URL

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["asset_count"] = self.object.assets.count()
        return ctx

    def form_valid(self, form):
        if self.object.assets.exists():
            messages.error(self.request, "ลบประเภทอุปกรณ์นี้ไม่ได้ เพราะยังมีอุปกรณ์ใช้อยู่")
            return redirect(self.get_success_url())
        messages.success(self.request, "ลบประเภทอุปกรณ์เรียบร้อยแล้ว")
        return super().form_valid(form)
