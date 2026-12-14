import csv
import json
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q

from .models import Ticket, TicketImage, TicketComment, TicketCommentImage
from .forms import TicketForm, TicketCommentForm
from assets.models import Branch
from .line_notify import notify_new_ticket, notify_ticket_update, send_line_reply


def _get_filtered_tickets(user):
    tickets = Ticket.objects.select_related(
        'branch', 'category', 'location', 'area', 'asset', 'requester', 'assigned_to'
    ).all().order_by('-created_at')

    if user.is_superuser or user.is_staff:
        return tickets

    user_branch = getattr(user, 'branch', None)
    if user_branch:
        return tickets.filter(Q(requester=user) | Q(branch=user_branch))
    return tickets.filter(requester=user)


@login_required
def dashboard(request):
    tickets = _get_filtered_tickets(request.user)
    branches = Branch.objects.filter(is_active=True)
    selected_branch = request.GET.get('branch', '')

    if selected_branch:
        tickets = tickets.filter(branch_id=selected_branch)

    total_count = tickets.count()
    open_count = tickets.filter(status='OPEN').count()
    progress_count = tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count()
    done_count = tickets.filter(status__in=['RESOLVED', 'CLOSED']).count()

    it_tickets = tickets.filter(service_type='IT')
    it_total = it_tickets.count()
    it_open = it_tickets.filter(status='OPEN').count()
    it_progress = it_tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count()
    it_done = it_tickets.filter(status__in=['RESOLVED', 'CLOSED']).count()

    bd_tickets = tickets.filter(service_type='BUILDING')
    bd_total = bd_tickets.count()
    bd_open = bd_tickets.filter(status='OPEN').count()
    bd_progress = bd_tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count()
    bd_done = bd_tickets.filter(status__in=['RESOLVED', 'CLOSED']).count()

    recent_tickets = tickets[:5]
    current_month = datetime.now().strftime('%Y-%m')

    return render(request, 'tickets/dashboard.html', {
        'branches': branches,
        'selected_branch': selected_branch,
        'current_month': current_month,
        'total_count': total_count,
        'open_count': open_count,
        'progress_count': progress_count,
        'done_count': done_count,
        'it_total': it_total,
        'it_open': it_open,
        'it_progress': it_progress,
        'it_done': it_done,
        'bd_total': bd_total,
        'bd_open': bd_open,
        'bd_progress': bd_progress,
        'bd_done': bd_done,
        'recent_tickets': recent_tickets,
    })


@login_required
def ticket_list(request, service_type=None):
    tickets = _get_filtered_tickets(request.user)
    branches = Branch.objects.filter(is_active=True)
    selected_branch = request.GET.get('branch', '')
    selected_status = request.GET.get('status', '')

    page_title = "รายการใบแจ้งซ่อมทั้งหมด"
    if service_type == 'IT':
        tickets = tickets.filter(service_type='IT')
        page_title = "💻 รายการแจ้งซ่อม IT"
    elif service_type == 'BUILDING':
        tickets = tickets.filter(service_type='BUILDING')
        page_title = "🏢 รายการแจ้งซ่อมอาคารและสถานที่"

    if selected_branch:
        tickets = tickets.filter(branch_id=selected_branch)
    if selected_status:
        tickets = tickets.filter(status=selected_status)

    paginator = Paginator(tickets, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'tickets/ticket_list.html', {
        'tickets': page_obj,
        'page_obj': page_obj,
        'current_type': service_type,
        'page_title': page_title,
        'branches': branches,
        'selected_branch': selected_branch,
        'selected_status': selected_status,
    })


@login_required
def ticket_create(request, service_type=None):
    s_type = service_type if service_type in ['IT', 'BUILDING'] else 'IT'
    form_title = "💻 แบบฟอร์มแจ้งซ่อมอุปกรณ์ IT / คอมพิวเตอร์" if s_type == 'IT' else "🏢 แบบฟอร์มแจ้งซ่อมอาคารและสถานที่"

    if request.method == 'POST':
        form = TicketForm(request.POST, request.FILES, service_type=s_type)
        valid_files = [f for f in request.FILES.getlist('images') if f.size > 0]

        if len(valid_files) < 1:
            form.add_error(None, "กรุณาแนบรูปภาพประกอบอย่างน้อย 1 รูป (สูงสุด 5 รูป)")
        elif len(valid_files) > 5:
            form.add_error(None, "แนบรูปภาพได้สูงสุดไม่เกิน 5 รูปครับ")

        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.service_type = s_type
            ticket.requester = request.user
            ticket.save()

            for f in valid_files[:5]:
                f.seek(0)
                TicketImage.objects.create(ticket=ticket, image=f)

            notify_new_ticket(ticket, request)
            return redirect('ticket_list_by_type', service_type=s_type)
    else:
        initial_data = {}
        if getattr(request.user, 'branch', None):
            initial_data['branch'] = request.user.branch
        form = TicketForm(service_type=s_type, initial=initial_data)

    return render(request, 'tickets/ticket_form.html', {
        'form': form,
        'service_type': s_type,
        'form_title': form_title,
    })


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related('branch', 'category', 'location', 'area', 'asset', 'requester', 'assigned_to'),
        pk=pk
    )

    if request.method == 'POST':
        old_status = ticket.status
        old_status_display = ticket.get_status_display()
        status_changed = False

        if request.user.is_staff:
            new_status = request.POST.get('status', '').strip()
            valid_statuses = dict(Ticket.STATUS_CHOICES)
            if new_status in valid_statuses and new_status != old_status:
                ticket.status = new_status
                if not ticket.assigned_to and new_status != 'OPEN':
                    ticket.assigned_to = request.user
                ticket.save()
                status_changed = True

        message_text = request.POST.get('message', '').strip()
        comment_files = [f for f in request.FILES.getlist('comment_images') if f.size > 0]
        saved_comment = None
        saved_img_count = 0

        if message_text or comment_files:
            saved_comment = TicketComment.objects.create(
                ticket=ticket,
                author=request.user,
                message=message_text if message_text else "(แนบรูปภาพประกอบ)"
            )
            for f in comment_files[:3]:
                f.seek(0)
                TicketCommentImage.objects.create(comment=saved_comment, image=f)
                saved_img_count += 1

        if status_changed or saved_comment:
            notify_ticket_update(
                ticket,
                status_changed=status_changed,
                old_status_display=old_status_display,
                comment=saved_comment,
                image_count=saved_img_count,
                actor=request.user,
                request=request
            )

        return redirect('ticket_detail', pk=ticket.pk)

    comment_form = TicketCommentForm()
    if 'message' in comment_form.fields:
        comment_form.fields['message'].required = False

    return render(request, 'tickets/ticket_detail.html', {
        'ticket': ticket,
        'comment_form': comment_form,
        'status_choices': Ticket.STATUS_CHOICES,
    })


@login_required
def ticket_print(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related('branch', 'category', 'location', 'area', 'asset', 'requester', 'assigned_to'),
        pk=pk
    )
    return render(request, 'tickets/ticket_print.html', {'ticket': ticket})


@login_required
def export_tickets_csv(request):
    tickets = _get_filtered_tickets(request.user)
    month_str = request.GET.get('month', '')
    branch_id = request.GET.get('branch', '')
    service_type = request.GET.get('service_type', '')

    if month_str:
        try:
            year_val, month_val = map(int, month_str.split('-'))
            tickets = tickets.filter(created_at__year=year_val, created_at__month=month_val)
        except ValueError:
            pass

    if branch_id:
        tickets = tickets.filter(branch_id=branch_id)
    if service_type in ['IT', 'BUILDING']:
        tickets = tickets.filter(service_type=service_type)

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    filename = f"service_desk_report_{month_str or 'all'}.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow([
        'เลขที่ใบงาน', 'ประเภทงาน', 'สาขา', 'หมวดหมู่', 'หัวข้อปัญหา',
        'รายละเอียดอาการเสีย', 'สถานที่เกิดเหตุ', 'บริเวณที่เกิดเหตุ',
        'อุปกรณ์/ครุภัณฑ์', 'ความเร่งด่วน', 'สถานะ', 'ผู้แจ้งซ่อม',
        'ผู้รับผิดชอบ', 'จำนวนรูปประกอบ', 'วันที่แจ้งซ่อม'
    ])

    for t in tickets:
        requester_name = f"{t.requester.first_name} {t.requester.last_name}".strip() or t.requester.username
        assigned_name = (f"{t.assigned_to.first_name} {t.assigned_to.last_name}".strip() or t.assigned_to.username) if t.assigned_to else "-"
        writer.writerow([
            f"#{t.id}",
            t.get_service_type_display(),
            f"{t.branch.code} - {t.branch.name}" if t.branch else "-",
            t.category.name if t.category else "-",
            t.title,
            t.description,
            str(t.location) if t.location else "-",
            str(t.area) if t.area else "-",
            str(t.asset) if t.asset else "-",
            t.get_priority_display(),
            t.get_status_display(),
            requester_name,
            assigned_name,
            t.images.count(),
            t.created_at.strftime('%d/%m/%Y %H:%M'),
        ])

    return response


@csrf_exempt
def line_webhook(request):
    if request.method == 'POST':
        try:
            body = json.loads(request.body.decode('utf-8'))
            for event in body.get('events', []):
                source = event.get('source', {})
                reply_token = event.get('replyToken')
                event_type = event.get('type')

                if source.get('type') == 'group':
                    group_id = source.get('groupId')
                    print(f"=== LINE GROUP ID DETECTED: {group_id} ===")

                    if event_type == 'join':
                        send_line_reply(
                            reply_token,
                            f"✅ บอท BD Service Desk เข้าร่วมกลุ่มเรียบร้อย!\nรหัส Group ID ของกลุ่มนี้คือ:\n{group_id}"
                        )
                    elif event_type == 'message':
                        text = event.get('message', {}).get('text', '').strip().lower()
                        if text in ['groupid', 'id', 'เช็คไอดี']:
                            send_line_reply(
                                reply_token,
                                f"📌 รหัส Group ID ของกลุ่มนี้คือ:\n{group_id}"
                            )
        except Exception as e:
            print("LINE Webhook Error:", e)
    return HttpResponse("OK")
