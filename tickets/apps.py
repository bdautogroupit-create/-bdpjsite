from django.apps import AppConfig

class TicketsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tickets'
    verbose_name = '3. ระบบใบแจ้งซ่อม (Service Desk)'

    def ready(self):
        import tickets.signals
