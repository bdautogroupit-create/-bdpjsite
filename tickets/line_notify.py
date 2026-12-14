import os
import requests

LINE_PUSH_URL = "https://" + "api.line.me/v2/bot/message/push"
LINE_REPLY_URL = "https://" + "api.line.me/v2/bot/message/reply"


def _get_base_url(request=None):
    if request:
        return f"{request.scheme}://{request.get_host()}"
    return "https://" + "bdpjsite.onrender.com"


def _build_info_row(label, value):
    return {
        "type": "box",
        "layout": "baseline",
        "spacing": "sm",
        "contents": [
            {
                "type": "text",
                "text": label,
                "color": "#888888",
                "size": "xs",
                "flex": 3
            },
            {
                "type": "text",
                "text": str(value) if value else "-",
                "wrap": True,
                "color": "#222222",
                "size": "xs",
                "weight": "bold",
                "flex": 7
            }
        ]
    }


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
                "altText": alt_text[:400],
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
        type_label = "💻 งานซ่อม IT"
        header_bg = "#1e3a5f"
        btn_color = "#0d6efd"
    else:
        group_id = os.environ.get("LINE_GROUP_ID_BUILDING", "")
        type_label = "🏢 งานซ่อมอาคาร"
        header_bg = "#b45309"
        btn_color = "#d97706"

    if not group_id:
        return False

    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    category_text = ticket.category.name if ticket.category else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    area_text = str(ticket.area) if ticket.area else "-"
    asset_text = str(ticket.asset) if ticket.asset else "-"
    requester_name = f"{ticket.requester.first_name} {ticket.requester.last_name}".strip() or ticket.requester.username
    img_count = ticket.images.count()
    detail_url = f"{_get_base_url(request)}/ticket/{ticket.id}/"

    bubble = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": header_bg,
            "paddingAll": "16px",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {
                            "type": "text",
                            "text": f"🔔 ใบแจ้งซ่อมใหม่ #{ticket.id}",
                            "color": "#ffffff",
                            "weight": "bold",
                            "size": "md",
                            "flex": 1
                        },
                        {
                            "type": "text",
                            "text": type_label,
                            "color": "#ffffff",
                            "size": "xs",
                            "align": "end",
                            "gravity": "center"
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
                _build_info_row("สาขา:", branch_text),
                _build_info_row("หมวดหมู่:", category_text),
                _build_info_row("สถานที่:", location_text),
                _build_info_row("บริเวณ:", area_text),
                _build_info_row("อุปกรณ์:", asset_text),
                _build_info_row("ความเร่งด่วน:", ticket.get_priority_display()),
                _build_info_row("ผู้แจ้งซ่อม:", requester_name),
                _build_info_row("รูปประกอบ:", f"{img_count} รูป"),
                {
                    "type": "separator",
                    "margin": "md"
                },
                {
                    "type": "text",
                    "text": "รายละเอียดอาการเสีย:",
                    "size": "xs",
                    "color": "#888888",
                    "margin": "md"
                },
                {
                    "type": "text",
                    "text": ticket.description or "-",
                    "size": "sm",
                    "color": "#333333",
                    "wrap": True,
                    "maxLines": 5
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
                    "color": btn_color,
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
    return send_line_flex(group_id, alt_text, bubble)


def notify_ticket_status_update(ticket, old_status_display, updated_by, request=None):
    if ticket.service_type == 'IT':
        group_id = os.environ.get("LINE_GROUP_ID_IT", "")
        type_label = "💻 งานซ่อม IT"
    else:
        group_id = os.environ.get("LINE_GROUP_ID_BUILDING", "")
        type_label = "🏢 งานซ่อมอาคาร"

    if not group_id:
        return False

    status_colors = {
        'OPEN': '#dc3545',
        'IN_PROGRESS': '#0d6efd',
        'PENDING_PARTS': '#fd7e14',
        'RESOLVED': '#198754',
        'CLOSED': '#495057',
    }
    header_bg = status_colors.get(ticket.status, '#0d6efd')

    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    location_text = str(ticket.location) if ticket.location else "-"
    area_text = f" ({ticket.area})" if ticket.area else ""
    tech_name = f"{updated_by.first_name} {updated_by.last_name}".strip() or updated_by.username
    detail_url = f"{_get_base_url(request)}/ticket/{ticket.id}/"

    bubble = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": header_bg,
            "paddingAll": "16px",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {
                            "type": "text",
                            "text": f"🔄 อัปเดตสถานะงาน #{ticket.id}",
                            "color": "#ffffff",
                            "weight": "bold",
                            "size": "md",
                            "flex": 1
                        },
                        {
                            "type": "text",
                            "text": type_label,
                            "color": "#ffffff",
                            "size": "xs",
                            "align": "end",
                            "gravity": "center"
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": ticket.get_status_display(),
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
                _build_info_row("หัวข้อปัญหา:", ticket.title),
                _build_info_row("สาขา:", branch_text),
                _build_info_row("สถานที่:", f"{location_text}{area_text}"),
                _build_info_row("สถานะเดิม:", old_status_display),
                _build_info_row("สถานะใหม่:", ticket.get_status_display()),
                _build_info_row("ผู้ดำเนินการ:", tech_name)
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
                    "color": header_bg,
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

    alt_text = f"🔄 อัปเดตสถานะ #{ticket.id} เป็น [{ticket.get_status_display()}]: {ticket.title}"
    return send_line_flex(group_id, alt_text, bubble)


def notify_new_comment(ticket, comment, image_count=0, request=None):
    if ticket.service_type == 'IT':
        group_id = os.environ.get("LINE_GROUP_ID_IT", "")
        type_label = "💻 งานซ่อม IT"
    else:
        group_id = os.environ.get("LINE_GROUP_ID_BUILDING", "")
        type_label = "🏢 งานซ่อมอาคาร"

    if not group_id:
        return False

    branch_text = f"{ticket.branch.code} - {ticket.branch.name}" if ticket.branch else "-"
    author_name = f"{comment.author.first_name} {comment.author.last_name}".strip() or comment.author.username
    role_tag = " (เจ้าหน้าที่/ช่าง)" if comment.author.is_staff else ""
    detail_url = f"{_get_base_url(request)}/ticket/{ticket.id}/"

    body_contents = [
        _build_info_row("หัวข้อปัญหา:", ticket.title),
        _build_info_row("สาขา:", branch_text),
        _build_info_row("ผู้บันทึก:", f"{author_name}{role_tag}"),
    ]
    if image_count > 0:
        body_contents.append(_build_info_row("รูปแนบเพิ่ม:", f"{image_count} รูป"))

    body_contents.extend([
        {
            "type": "separator",
            "margin": "md"
        },
        {
            "type": "text",
            "text": "ข้อความบันทึก:",
            "size": "xs",
            "color": "#888888",
            "margin": "md"
        },
        {
            "type": "text",
            "text": comment.message or "-",
            "size": "sm",
            "color": "#222222",
            "wrap": True,
            "maxLines": 6
        }
    ])

    bubble = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": "#0f766e",
            "paddingAll": "16px",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {
                            "type": "text",
                            "text": f"💬 บันทึกใหม่ในใบงาน #{ticket.id}",
                            "color": "#ffffff",
                            "weight": "bold",
                            "size": "md",
                            "flex": 1
                        },
                        {
                            "type": "text",
                            "text": type_label,
                            "color": "#ffffff",
                            "size": "xs",
                            "align": "end",
                            "gravity": "center"
                        }
                    ]
                }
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
                    "color": "#0f766e",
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

    alt_text = f"💬 บันทึกใหม่ในใบงาน #{ticket.id} โดย {author_name}: {comment.message[:60]}"
    return send_line_flex(group_id, alt_text, bubble)
