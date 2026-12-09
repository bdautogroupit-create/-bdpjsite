import os
import json
import urllib.request
from django.core.mail import send_mail
from django.contrib.auth import get_user_model

User = get_user_model()

def send_line_message(target_id, text):
    token = os.environ.get('LINE_CHANNEL_ACCESS_TOKEN')
    if not token or not target_id:
        return

    url = 'https://api.line.me/v2/bot/message/push'
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {token}'
    }
    data = {
        'to': target_id,
        'messages': [{'type': 'text', 'text': text}]
    }
    req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            pass
    except Exception as e:
        print(f"LINE Notification Error: {e}")

def send_ticket_notification(ticket):
    service_name = "งานซ่อม IT" if ticket.service_type == 'IT' else "งานซ่อมอาคาร"
    requester_name = ticket.requester.get_full_name() or ticket.requester.username
    branch_name = str(ticket.branch) if getattr(ticket, 'branch', None) else "-"
    location_name = str(ticket.location) if ticket.location else "-"
    category_name = ticket.category.name if ticket.category else "-"

    message = (
        f"🔔 มีใบแจ้งซ่อมใหม่ (#{ticket.id})\n"
        f"สาขา: {branch_name}\n"
        f"ประเภท: {service_name} ({category_name})\n"
        f"หัวข้อ: {ticket.title}\n"
        f"สถานที่: {location_name}\n"
        f"ความเร่งด่วน: {ticket.get_priority_display()}\n"
        f"ผู้แจ้ง: {requester_name}\n"
        f"รายละเอียด: {ticket.description}"
    )

    if ticket.service_type == 'IT':
        target_id = os.environ.get('LINE_IT_TARGET_ID') or os.environ.get('LINE_TARGET_ID')
    else:
        target_id = os.environ.get('LINE_BUILDING_TARGET_ID') or os.environ.get('LINE_TARGET_ID')
    
    send_line_message(target_id, message)

    if os.environ.get('EMAIL_HOST_USER'):
        recipients = list(
            User.objects.filter(is_staff=True, is_active=True)
            .exclude(email='')
            .values_list('email', flat=True)
        )
        if recipients:
            try:
                send_mail(
                    subject=f"[BD AUTO Service Desk] แจ้งซ่อมใหม่ #{ticket.id} ({branch_name}): {ticket.title}",
                    message=message,
                    from_email=os.environ.get('EMAIL_HOST_USER'),
                    recipient_list=recipients,
                    fail_silently=True,
                )
            except Exception as e:
                print(f"Email Notification Error: {e}")
