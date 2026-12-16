import os
from datetime import timedelta
import requests
from django.utils import timezone

LINE_PUSH_URL = "https://" + "api.line.me/v2/bot/message/push"
LINE_REPLY_URL = "https://" + "api.line.me/v2/bot/message/reply"

STATUS_THEME = {
    'OPEN': ('📌', '#dc2626'),
    'IN_PROGRESS': ('🔧', '#1d4ed8'),
    'PENDING_PARTS': ('⏳', '#d97706'),
    'RESOLVED': ('✅', '#15803d'),
    'CLOSED': ('🏁', '#374151'),
}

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
        "messages": [{"type": "text", "text": message_text}]
    }
    try:
        res = requests.post(LINE_PUSH_URL, headers=headers, json=payload, timeout=10)
        return res.status_code == 200
    except Exception as e:
        print("LINE Push Error:", e)
        return False

def send_line_flex(target_id, alt_text, flex_contents):
    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "").strip()
    if not token or not target_id:
        return False

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    payload = {
        "to": target_id.strip(),
        "messages": [{"type": "flex", "altText": alt_text, "contents": flex_contents}]
    }
    try:
        res = requests.post(LINE_PUSH_URL, headers=headers, json=payload, timeout=10)
        if res.status_code != 200:
            print("LINE Flex Error:", res.status_code, res.text)
        return res.status_code == 200
    except Exception as e:
        print("LINE Flex Exception:", e)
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
        "messages": [{"type": "text", "text": message_text}]
    }
    try:
        res = requests.post(LINE_REPLY_URL, headers=headers, json=payload, timeout=10)
        return res.status_code == 200
    except Exception as e:
        print("LINE Reply Error:", e)
        return False

def _make_info_row(label, value, value_color="#111827", value_weight="bold"):
    return {
        "type": "box",
        "layout": "baseline",
        "spacing": "sm",
        "contents": [
            {"type": "text", "text": label, "color": "#6b7280", "size": "xs", "flex": 4},
            {"type": "text", "text": str(value) if value else "-", "wrap": True, "color": value_color, "size": "xs", "weight": value_weight, "flex": 6}
        ]
    }

def _get_building_group():
    group_id = os.environ.get("LINE_GROUP_ID_BUILDING", "").strip()
    return group_id, "🏢 แจ้งซ่อมอาคาร", "#b45309"

def _get_base_url(request=None):
    base_url = "https://" + "bdpjsite.onrender.com"
    if request:
        base_url = f"{request.scheme}://{request.get_host()}"
    return base_url

def _get_detail_url(ticket, request=None):
    return f"{_get_base_url(request)}/ticket/{ticket.id}/"

def notify_new_ticket(ticket, request=None):
    group_id, type_label, header_color = _get_building_group()
    if not group_id:
        return False

    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    category_text = ticket.category.name if ticket.category else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    area_text = str(ticket.area) if ticket.area else "-"
    requester_name = f"{ticket.requester.first_name} {ticket.requester.last_name}".strip() or ticket.requester.username
    img_count = ticket.images.count()
    detail_url = _get_detail_url(ticket, request)
    priority_color = "#dc2626" if ticket.priority in ['URGENT', 'HIGH'] else "#111827"

    flex_contents = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": header_color,
            "paddingAll": "16px",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "alignItems": "center",
                    "contents": [
                        {"type": "text", "text": f"🔔 ใบแจ้งซ่อมใหม่ #{ticket.id}", "color": "#ffffff", "weight": "bold", "size": "md", "flex": 7},
                        {"type": "text", "text": type_label, "color": "#fef3c7", "size": "xs", "align": "end", "flex": 5}
                    ]
                },
                {"type": "text", "text": ticket.title, "color": "#ffffff", "weight": "bold", "size": "lg", "wrap": True, "margin": "sm"}
            ]
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "spacing": "sm",
            "paddingAll": "16px",
            "contents": [
                _make_info_row("สาขา:", branch_text),
                _make_info_row("หมวดหมู่:", category_text),
                _make_info_row("สถานที่:", location_text),
                _make_info_row("บริเวณ:", area_text),
                _make_info_row("ความเร่งด่วน:", ticket.get_priority_display(), value_color=priority_color),
                _make_info_row("ผู้แจ้งซ่อม:", requester_name),
                _make_info_row("รูปประกอบ:", f"{img_count} รูป"),
                {"type": "separator", "margin": "md"},
                {"type": "text", "text": "รายละเอียดอาการเสีย:", "color": "#6b7280", "size": "xs", "margin": "md"},
                {"type": "text", "text": ticket.description or "-", "color": "#1f2937", "size": "sm", "wrap": True}
            ]
        },
        "footer": {
            "type": "box",
            "layout": "vertical",
            "paddingAll": "12px",
            "contents": [
                {
                    "type": "button",
                    "style": "primary",
                    "color": header_color,
                    "height": "md",
                    "action": {"type": "uri", "label": "🔍 เปิดดูใบงาน / รูปภาพ", "uri": detail_url}
                }
            ]
        }
    }
    alt_text = f"🔔 ใบแจ้งซ่อมอาคารใหม่ #{ticket.id}: {ticket.title} ({branch_text})"
    return send_line_flex(group_id, alt_text, flex_contents)

def notify_ticket_update(ticket, status_changed=False, old_status_display="", comment=None, image_count=0, actor=None, updated_by=None, request=None):
    group_id, type_label, _ = _get_building_group()
    if not group_id:
        return False

    user_actor = actor or updated_by
    icon, card_color = STATUS_THEME.get(ticket.status, ('🔄', '#2563eb'))
    new_status_display = ticket.get_status_display()
    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    if ticket.area:
        location_text = f"{location_text} ({ticket.area})"
    detail_url = _get_detail_url(ticket, request)

    if user_actor:
        actor_name = f"{user_actor.first_name} {user_actor.last_name}".strip() or user_actor.username
        role_tag = " (เจ้าหน้าที่/ช่าง)" if user_actor.is_staff else ""
    elif comment:
        actor_name = f"{comment.author.first_name} {comment.author.last_name}".strip() or comment.author.username
        role_tag = " (เจ้าหน้าที่/ช่าง)" if comment.author.is_staff else ""
    else:
        actor_name = "-"
        role_tag = ""

    header_title = f"{icon} อัปเดตงาน #{ticket.id}" if status_changed else f"💬 บันทึกใหม่ #{ticket.id}"
    header_contents = [
        {
            "type": "box",
            "layout": "horizontal",
            "alignItems": "center",
            "contents": [
                {"type": "text", "text": header_title, "color": "#ffffff", "weight": "bold", "size": "md", "flex": 7},
                {"type": "text", "text": type_label, "color": "#f3f4f6", "size": "xs", "align": "end", "flex": 5}
            ]
        }
    ]
    if status_changed:
        header_contents.append({"type": "text", "text": new_status_display, "color": "#ffffff", "weight": "bold", "size": "xl", "margin": "sm"})

    body_contents = [
        _make_info_row("หัวข้อปัญหา:", ticket.title),
        _make_info_row("สาขา:", branch_text),
        _make_info_row("สถานที่:", location_text),
    ]
    if status_changed:
        body_contents.append(_make_info_row("สถานะเดิม:", old_status_display, value_color="#6b7280", value_weight="regular"))
        body_contents.append(_make_info_row("สถานะใหม่:", new_status_display, value_color=card_color))
    else:
        body_contents.append(_make_info_row("สถานะปัจจุบัน:", new_status_display, value_color=card_color))

    body_contents.append(_make_info_row("ผู้ดำเนินการ:", f"{actor_name}{role_tag}"))
    if image_count > 0:
        body_contents.append(_make_info_row("รูปแนบเพิ่ม:", f"{image_count} รูป", value_color="#2563eb"))

    if comment and comment.message:
        body_contents.extend([
            {"type": "separator", "margin": "md"},
            {"type": "text", "text": "ข้อความบันทึก:", "color": "#6b7280", "size": "xs", "margin": "md"},
            {"type": "text", "text": comment.message, "color": "#1f2937", "size": "sm", "wrap": True}
        ])

    flex_contents = {
        "type": "bubble",
        "size": "mega",
        "header": {"type": "box", "layout": "vertical", "backgroundColor": card_color, "paddingAll": "16px", "contents": header_contents},
        "body": {"type": "box", "layout": "vertical", "spacing": "sm", "paddingAll": "16px", "contents": body_contents},
        "footer": {
            "type": "box",
            "layout": "vertical",
            "paddingAll": "12px",
            "contents": [
                {
                    "type": "button",
                    "style": "primary",
                    "color": card_color,
                    "height": "md",
                    "action": {"type": "uri", "label": "📋 เปิดดูใบงาน / รูปภาพ", "uri": detail_url}
                }
            ]
        }
    }
    alt_text = f"{header_title}: {new_status_display} ({ticket.title})"
    return send_line_flex(group_id, alt_text, flex_contents)

def send_daily_summary(request=None):
    from .models import Ticket

    group_id, type_label, _ = _get_building_group()
    if not group_id:
        return False

    now_local = timezone.localtime(timezone.now())
    date_label = now_local.strftime("%d/%m/%Y")
    yesterday_date = (now_local - timedelta(days=1)).date()

    qs = Ticket.objects.select_related('branch', 'location').filter(service_type='BUILDING')
    open_qs = qs.filter(status='OPEN').order_by('created_at')
    in_progress_count = qs.filter(status='IN_PROGRESS').count()
    pending_parts_count = qs.filter(status='PENDING_PARTS').count()
    resolved_yesterday_count = qs.filter(
        status__in=['RESOLVED', 'CLOSED'],
        updated_at__date=yesterday_date
    ).count()

    open_count = open_qs.count()
    dashboard_url = f"{_get_base_url(request)}/"

    body_contents = [
        _make_info_row("📌 รอดำเนินการ:", f"{open_count} งาน", value_color="#dc2626"),
        _make_info_row("🔧 กำลังดำเนินการ:", f"{in_progress_count} งาน", value_color="#1d4ed8"),
        _make_info_row("⏳ รออะไหล่ / ผู้รับเหมา:", f"{pending_parts_count} งาน", value_color="#d97706"),
        _make_info_row("✅ ปิดงานเมื่อวาน:", f"{resolved_yesterday_count} งาน", value_color="#15803d"),
    ]

    top_open = list(open_qs[:5])
    if top_open:
        body_contents.extend([
            {"type": "separator", "margin": "md"},
            {"type": "text", "text": "🔥 งานรอดำเนินการค้างนาน (สูงสุด 5 รายการ):", "color": "#dc2626", "weight": "bold", "size": "xs", "margin": "md"}
        ])
        for idx, t in enumerate(top_open, start=1):
            b_code = t.branch.code if t.branch else "-"
            created_str = timezone.localtime(t.created_at).strftime("%d/%m")
            body_contents.append({
                "type": "text",
                "text": f"{idx}. #{t.id} [{b_code}] {t.title} ({created_str})",
                "color": "#1f2937",
                "size": "xs",
                "wrap": True,
                "margin": "xs"
            })
    else:
        body_contents.extend([
            {"type": "separator", "margin": "md"},
            {"type": "text", "text": "🎉 ไม่มีใบงานค้างรอดำเนินการครับ", "color": "#15803d", "weight": "bold", "size": "xs", "margin": "md"}
        ])

    flex_contents = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": "#1e3a5f",
            "paddingAll": "16px",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "alignItems": "center",
                    "contents": [
                        {"type": "text", "text": "📊 สรุปงานประจำวัน", "color": "#ffffff", "weight": "bold", "size": "md", "flex": 7},
                        {"type": "text", "text": type_label, "color": "#fde68a", "size": "xs", "align": "end", "flex": 5}
                    ]
                },
                {"type": "text", "text": f"ประจำวันที่ {date_label}", "color": "#e2e8f0", "size": "sm", "margin": "xs"}
            ]
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "spacing": "sm",
            "paddingAll": "16px",
            "contents": body_contents
        },
        "footer": {
            "type": "box",
            "layout": "vertical",
            "paddingAll": "12px",
            "contents": [
                {
                    "type": "button",
                    "style": "primary",
                    "color": "#1e3a5f",
                    "height": "md",
                    "action": {"type": "uri", "label": "📊 เปิดหน้า Dashboard", "uri": dashboard_url}
                }
            ]
        }
    }

    alt_text = f"📊 สรุปงานซ่อมอาคารประจำวันที่ {date_label}: รอดำเนินการ {open_count} งาน, กำลังดำเนินการ {in_progress_count} งาน"
    return send_line_flex(group_id, alt_text, flex_contents)
