from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from tickets import views as ticket_views
from accounts import views as account_views
from django.http import HttpResponse
from tickets.views import line_webhook  # <-- เพิ่ม import ด้านบน

admin.site.site_header = "ระบบแจ้งซ่อมออนไลน์ (IT & Building Service Desk)"
admin.site.site_title = "Service Desk Admin"
admin.site.index_title = "เมนูจัดการข้อมูลระบบ"

urlpatterns = [
    path('ping/', lambda request: HttpResponse('OK'), name='ping'), 
    path('line/webhook/', line_webhook, name='line_webhook'),  # <-- เพิ่มบรรทัดนี้
    path('admin/', admin.site.urls),
    path('accounts/register/', account_views.register, name='register'),
    path('accounts/', include('django.contrib.auth.urls')),

    # หน้า Dashboard (หน้าแรกสุด)
    path('', ticket_views.dashboard, name='dashboard'),
    path('dashboard/', ticket_views.dashboard, name='dashboard_alt'),

    # หน้ารายการใบงาน (รวมทั้งหมด / แยก IT / แยก อาคาร)
    path('tickets/', ticket_views.ticket_list, name='ticket_list'),
    path('it/', ticket_views.ticket_list, {'service_type': 'IT'}, name='ticket_list_it'),
    path('building/', ticket_views.ticket_list, {'service_type': 'BUILDING'}, name='ticket_list_building'),
    path('list/<str:service_type>/', ticket_views.ticket_list, name='ticket_list_by_type'),

    # หน้าฟอร์มแจ้งซ่อม, หน้ารายละเอียดใบงาน, และหน้าพิมพ์เอกสาร A4
    path('create/<str:service_type>/', ticket_views.ticket_create, name='ticket_create'),
    path('ticket/<int:pk>/', ticket_views.ticket_detail, name='ticket_detail'),
    path('ticket/<int:pk>/print/', ticket_views.ticket_print, name='ticket_print'),

    # ส่งออกรายงาน Excel / CSV
    path('export/csv/', ticket_views.export_tickets_csv, name='export_tickets_csv'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
