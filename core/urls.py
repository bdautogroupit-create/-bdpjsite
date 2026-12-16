from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from tickets import views as ticket_views
from accounts import views as account_views
from django.http import HttpResponse

admin.site.site_header = "ระบบแจ้งซ่อมอาคารและสถานที่ (Building Service Desk)"
admin.site.site_title = "Building Service Desk Admin"
admin.site.index_title = "เมนูจัดการข้อมูลระบบ"

urlpatterns = [
    path('ping/', lambda request: HttpResponse('OK'), name='ping'),
    path('line/webhook/', ticket_views.line_webhook, name='line_webhook'),
    path('line/daily-summary/', ticket_views.daily_summary_cron, name='daily_summary_cron'),
    path('line/send-summary-now/', ticket_views.send_summary_now, name='send_summary_now'),
    path('admin/', admin.site.urls),
    path('accounts/register/', account_views.register, name='register'),
    path('accounts/', include('django.contrib.auth.urls')),

    path('', ticket_views.dashboard, name='dashboard'),
    path('dashboard/', ticket_views.dashboard, name='dashboard_alt'),

    path('tickets/', ticket_views.ticket_list, name='ticket_list'),
    path('building/', ticket_views.ticket_list, name='ticket_list_building'),

    path('create/', ticket_views.ticket_create, name='ticket_create'),
    path('ticket/<int:pk>/', ticket_views.ticket_detail, name='ticket_detail'),
    path('ticket/<int:pk>/print/', ticket_views.ticket_print, name='ticket_print'),

    path('export/csv/', ticket_views.export_tickets_csv, name='export_tickets_csv'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
