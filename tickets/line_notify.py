import os
import requests

LINE_PUSH_URL = "https://" + "api.line.me/v2/bot/message/push"
LINE_REPLY_URL = "https://" + "api.line.me/v2/bot/message/reply"

STATUS_THEME = {
    'OPEN': ('📌', '#dc2626'),           # แดงสด (รอดำเนินการ)
    'IN_PROGRESS': ('🔧', '#1d4ed8'),    # น้ำเงินเข้ม (กำลังดำเนินการ)
    'PENDING_PARTS': ('⏳', '#d97706'),  # ส้มทอง (รออะไหล่)
    'RESOLVED': ('✅', '#15803d'),       # เขียวสด (ซ่อมเสร็จแล้ว)
    'CLOSED': ('🏁', '#374151'),         # เทาเข้ม (ปิดงาน)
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
        "messages": [
            {
                "type": "flex",
                "altText": alt_text,
                "contents": flex_contents
            }
        ]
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


def _make_info_row(label, value, value_color="#111827", value_weight="bold"):
    return {
        "type": "box",
        "layout": "baseline",
        "spacing": "sm",
        "contents": [
            {
                "type": "text",
                "text": label,
                "color": "#6b7280",
                "size": "xs",
                "flex": 3
            },
            {
                "type": "text",
                "text": str(value) if value else "-",
                "wrap": True,
                "color": value_color,
                "size": "xs",
                "weight": value_weight,
                "flex": 7
            }
        ]
    }


def _get_group_and_type(ticket):
    if ticket.service_type == 'IT':
        return os.environ.get("LINE_GROUP_ID_IT", ""), "💻 งานซ่อม IT", "#1e3a5f"
    return os.environ.get("LINE_GROUP_ID_BUILDING", ""), "🏢 งานซ่อมอาคาร", "#b45309"


def _get_detail_url(ticket, request=None):
    base_url = "https://" + "bdpjsite.onrender.com"
    if request:
        base_url = f"{request.scheme}://{request.get_host()}"
    return f"{base_url}/ticket/{ticket.id}/"


def notify_new_ticket(ticket, request=None):
    group_id, type_label, header_color = _get_group_and_type(ticket)
    if not group_id:
        return False

    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    category_text = ticket.category.name if ticket.category else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    area_text = str(ticket.area) if ticket.area else "-"
    asset_text = str(ticket.asset) if ticket.asset else "-"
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
                        {
                            "type": "text",
                            "text": f"🔔 ใบแจ้งซ่อมใหม่ #{ticket.id}",
                            "color": "#ffffff",
                            "weight": "bold",
                            "size": "md",
                            "flex": 7
                        },
                        {
                            "type": "text",
                            "text": type_label,
                            "color": "#e5e7eb",
                            "size": "xs",
                            "align": "end",
                            "flex": 5
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": ticket.title,
                    "color": "#ffffff",
                    "weight": "bold",
                    "size": "lg",
                    "wrap": True,
                    "margin": "sm"
                }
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
                _make_info_row("อุปกรณ์:", asset_text),
                _make_info_row("ความเร่งด่วน:", ticket.get_priority_display(), value_color=priority_color),
                _make_info_row("ผู้แจ้งซ่อม:", requester_name),
                _make_info_row("รูปประกอบ:", f"{img_count} รูป"),
                {
                    "type": "separator",
                    "margin": "md"
                },
                {
                    "type": "text",
                    "text": "รายละเอียดอาการเสีย:",
                    "color": "#6b7280",
                    "size": "xs",
                    "margin": "md"
                },
                {
                    "type": "text",
                    "text": ticket.description or "-",
                    "color": "#1f2937",
                    "size": "sm",
                    "wrap": True
                }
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
                    "action": {
                        "type": "uri",
                        "label": "🔍 เปิดดูใบงาน / รูปภาพ",
                        "uri": detail_url
                    }
                }
            ]
        }
    }

    alt_text = f"🔔 ใบแจ้งซ่อมใหม่ #{ticket.id}: {ticket.title} ({branch_text})"
    return send_line_flex(group_id, alt_text, flex_contents)


def notify_ticket_status_update(ticket, old_status_display, updated_by, request=None):
    group_id, type_label, _ = _get_group_and_type(ticket)
    if not group_id:
        return False

    icon, card_color = STATUS_THEME.get(ticket.status, ('🔄', '#2563eb'))
    new_status_display = ticket.get_status_display()
    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    if ticket.area:
        location_text = f"{location_text} ({ticket.area})"
    actor_name = f"{updated_by.first_name} {updated_by.last_name}".strip() or updated_by.username
    detail_url = _get_detail_url(ticket, request)

    flex_contents = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": card_color,
            "paddingAll": "16px",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "alignItems": "center",
                    "contents": [
                        {
                            "type": "text",
                            "text": f"{icon} อัปเดตงาน #{ticket.id}",
                            "color": "#ffffff",
                            "weight": "bold",
                            "size": "md",
                            "flex": 7
                        },
                        {
                            "type": "text",
                            "text": type_label,
                            "color": "#f3f4f6",
                            "size": "xs",
                            "align": "end",
                            "flex": 5
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": new_status_display,
                    "color": "#ffffff",
                    "weight": "bold",
                    "size": "xl",
                    "margin": "sm"
                }
            ]
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "spacing": "sm",
            "paddingAll": "16px",
            "contents": [
                _make_info_row("หัวข้อปัญหา:", ticket.title),
                _make_info_row("สาขา:", branch_text),
                _make_info_row("สถานที่:", location_text),
                _make_info_row("สถานะเดิม:", old_status_display, value_color="#6b7280", value_weight="regular"),
                _make_info_row("สถานะใหม่:", new_status_display, value_color=card_color),
                _make_info_row("ผู้ดำเนินการ:", actor_name),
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
                    "color": card_color,
                    "height": "md",
                    "action": {
                        "type": "uri",
                        "label": "📋 เปิดดูรายละเอียดใบงาน",
                        "uri": detail_url
                    }
                }
            ]
        }
    }

    alt_text = f"{icon} อัปเดตงาน #{ticket.id}: {new_status_display} ({ticket.title})"
    return send_line_flex(group_id, alt_text, flex_contents)


def notify_new_comment(ticket, comment, image_count=0, request=None, old_status_display=None):
    group_id, type_label, _ = _get_group_and_type(ticket)
    if not group_id:
        return False

    icon, card_color = STATUS_THEME.get(ticket.status, ('💬', '#0f766e'))
    new_status_display = ticket.get_status_display()
    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    author_name = f"{comment.author.first_name} {comment.author.last_name}".strip() or comment.author.username
    role_tag = " (เจ้าหน้าที่/ช่าง)" if comment.author.is_staff else ""
    detail_url = _get_detail_url(ticket, request)

    header_contents = [
        {
            "type": "box",
            "layout": "horizontal",
            "alignItems": "center",
            "contents": [
                {
                    "type": "text",
                    "text": f"{icon} อัปเดตงาน #{ticket.id}" if old_status_display else f"💬 บันทึกใหม่ #{ticket.id}",
                    "color": "#ffffff",
                    "weight": "bold",
                    "size": "md",
                    "flex": 7
                },
                {
                    "type": "text",
                    "text": type_label,
                    "color": "#f3f4f6",
                    "size": "xs",
                    "align": "end",
                    "flex": 5
                }
            ]
        }
    ]

    if old_status_display:
        header_contents.append({
            "type": "text",
            "text": new_status_display,
            "color": "#ffffff",
            "weight": "bold",
            "size": "lg",
            "margin": "sm"
        })

    body_contents = [
        _make_info_row("หัวข้อปัญหา:", ticket.title),
        _make_info_row("สาขา:", branch_text),
    ]

    if old_status_display:
        body_contents.append(_make_info_row("สถานะ:", f"{old_status_display} ➡️ {new_status_display}", value_color=card_color))
    else:
        body_contents.append(_make_info_row("สถานะปัจจุบัน:", new_status_display, value_color=card_color))

    body_contents.append(_make_info_row("ผู้บันทึก:", f"{author_name}{role_tag}"))

    if image_count > 0:
        body_contents.append(_make_info_row("รูปแนบเพิ่ม:", f"{image_count} รูป", value_color="#2563eb"))

    body_contents.extend([
        {
            "type": "separator",
            "margin": "md"
        },
        {
            "type": "text",
            "text": "ข้อความบันทึก:",
            "color": "#6b7280",
            "size": "xs",
            "margin": "md"
        },
        {
            "type": "text",
            "text": comment.message or "-",
            "color": "#1f2937",
            "size": "sm",
            "wrap": True
        }
    ])

    flex_contents = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": card_color,
            "paddingAll": "16px",
            "contents": header_contents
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
                    "color": card_color,
                    "height": "md",
                    "action": {
                        "type": "uri",
                        "label": "💬 เปิดดูบันทึก / รูปภาพ",
                        "uri": detail_url
                    }
                }
            ]
        }
    }

    alt_text = f"{icon} อัปเดตใบงาน #{ticket.id} ({new_status_display}) โดย {author_name}"
    return send_line_flex(group_id, alt_text, flex_contents)
