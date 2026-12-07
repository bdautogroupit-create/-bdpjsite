from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Ticket
from .notifications import send_ticket_notification

@receiver(post_save, sender=Ticket)
def notify_on_new_ticket(sender, instance, created, **kwargs):
    if created:
        send_ticket_notification(instance)
