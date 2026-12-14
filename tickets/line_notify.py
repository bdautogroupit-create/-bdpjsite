import os
import requests

LINE_PUSH_URL = "https://" + "api.line.me/v2/bot/message/push"
LINE_REPLY_URL = "https://" + "api.line.me/v2/bot/message/reply"

def send_line_push(target_id, message_text):
    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "").strip()
    if not token or not target_id:
        return False

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    payload = {
        "to": target_id.strip(),
        "messages": [
            {
                "type": "text",
                "text": message_text
            }
        ]
    }
    try:
        res = requests.post(LINE_PUSH_URL, headers=headers, json=payload, timeout=10)
        return res.status_code == 200
    except Exception as e:
        print("LINE Push Error:", e)
        return False

def send_line_reply(reply_token, message_text):
    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "").strip()
    if not token or not reply_token:
        return False

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    payload = {
        "replyToken": reply_token,
        "messages": [
            {
                "type": "text",
                "text": message_text
            }
        ]
    }
    try:
        res = requests.post(LINE_REPLY_URL, headers=headers, json=payload, timeout=10)
        return res.status_code == 200
    except Exception as e:
        print("LINE Reply Error:", e)
        return False

def notify_new_ticket(ticket, request=None):
    if ticket.service_type == 'IT':
        group_id = os.environ.get("LINE_GROUP_ID_IT", "")
        type_label = "💻 แจ้งซ่อม IT"
    else:
        group_id = os.environ.get("LINE_GROUP_ID_BUILDING", "")
        type_label = "🏢 แจ้งซ่อมอาคาร"

    if not group_id:
        return False

    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    category_text = ticket.category.name if ticket.category else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    area_text = str(ticket.area) if ticket.area else "-"
    asset_text = str(ticket.asset) if ticket.asset else "-"
    requester_name = f"{ticket.requester.first_name} {ticket.requester.last_name}".strip() or ticket.requester.username
    img_count = ticket.images.count()

    base_url = "https://" + "bdpjsite.onrender.com"
    if request:
        base_url = f"{request.scheme}://{request.get_host()}"
    detail_url = f"{base_url}/ticket/{ticket.id}/"

    msg = (
        f"🔔 ใบแจ้งซ่อมใหม่ #{ticket.id}\n"
        f"ประเภท: {type_label}\n"
        f"สาขา: {branch_text}\n"
        f"หมวดหมู่: {category_text}\n"
        f"หัวข้อ: {ticket.title}\n"
        f"สถานที่: {location_text}\n"
        f"บริเวณ: {area_text}\n"
        f"อุปกรณ์: {asset_text}\n"
        f"ความเร่งด่วน: {ticket.get_priority_display()}\n"
        f"ผู้แจ้ง: {requester_name}\n"
        f"รูปประกอบ: {img_count} รูป\n"
        f"รายละเอียด: {ticket.description}\n"
        f"------------------\n"
        f"🔗 เปิดดูใบงาน:\n{detail_url}"
    )
    return send_line_push(group_id, msg)

def notify_ticket_status_update(ticket, updated_by, old_status_display=None, request=None):
    if ticket.service_type == 'IT':
        group_id = os.environ.get("LINE_GROUP_ID_IT", "")
        type_label = "💻 งานซ่อม IT"
    else:
        group_id = os.environ.get("LINE_GROUP_ID_BUILDING", "")
        type_label = "🏢 งานซ่อมอาคาร"

    if not group_id:
        return False

    status_icons = {
        'OPEN': '🔴',
        'IN_PROGRESS': '🔧',
        'PENDING_PARTS': '⏳',
        'RESOLVED': '✅',
        'CLOSED': '🏁',
    }
    icon = status_icons.get(ticket.status, '📌')
    new_status_display = ticket.get_status_display()

    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    area_text = f" ({ticket.area})" if ticket.area else ""
    tech_name = f"{updated_by.first_name} {updated_by.last_name}".strip() or updated_by.username

    base_url = "https://" + "bdpjsite.onrender.com"
    if request:
        base_url = f"{request.scheme}://{request.get_host()}"
    detail_url = f"{base_url}/ticket/{ticket.id}/"

    status_line = f"{icon} สถานะใหม่: {new_status_display}"
    if old_status_display and old_status_display != new_status_display:
        status_line = f"{icon} สถานะ: {old_status_display} ➡️ {new_status_display}"

    msg = (
        f"📢 อัปเดตสถานะใบแจ้งซ่อม #{ticket.id}\n"
        f"{status_line}\n"
        f"ประเภท: {type_label}\n"
        f"สาขา: {branch_text}\n"
        f"หัวข้อ: {ticket.title}\n"
        f"สถานที่: {location_text}{area_text}\n"
        f"ผู้ดำเนินการ: {tech_name}\n"
        f"------------------\n"
        f"🔗 เปิดดูใบงาน:\n{detail_url}"
    )
    return send_line_push(group_id, msg)
