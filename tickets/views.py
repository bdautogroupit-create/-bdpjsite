import json
import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import Ticket, TicketImage, TicketComment, TicketCommentImage, Category
from .forms import TicketForm, TicketCommentForm
from assets.models import Branch
from .line_notify import notify_new_ticket, notify_ticket_update, send_line_reply


def _get_filtered_tickets(user):
    tickets = Ticket.objects.select_related(
        'branch', 'category', 'location', 'area', 'asset', 'requester', 'assigned_to'
    ).all().order_by('-created_at')

    if not user.is_staff:
        if hasattr(user, 'branch') and user.branch:
            tickets = tickets.filter(branch=user.branch)
        else:
            tickets = tickets.filter(requester=user)
    return tickets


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
    current_month = timezone.localtime(timezone.now()).strftime('%Y-%m')

    return render(request, 'tickets/dashboard.html', {
        'branches': branches,
        'selected_branch': selected_branch,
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
        'current_month': current_month,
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
def ticket_create(request, service_type):
    s_type = service_type.upper()
    if s_type not in ['IT', 'BUILDING']:
        return redirect('dashboard')

    image_error = None
    if request.method == 'POST':
        form = TicketForm(request.POST, request.FILES, service_type=s_type)
        files = request.FILES.getlist('images')

        if s_type == 'IT' and not (1 <= len(files) <= 3):
            image_error = "งานแจ้งซ่อม IT กรุณาแนบรูปภาพ 1 ถึง 3 รูป"
        elif s_type == 'BUILDING' and not (3 <= len(files) <= 5):
            image_error = "งานแจ้งซ่อมอาคาร กรุณาแนบรูปภาพ 3 ถึง 5 รูป"

        if form.is_valid() and not image_error:
            ticket = form.save(commit=False)
            ticket.requester = request.user
            ticket.service_type = s_type
            ticket.save()

            for f in files:
                if f.size > 0:
                    f.seek(0)
                    TicketImage.objects.create(ticket=ticket, image=f)

            notify_new_ticket(ticket, request)
            return redirect('ticket_list_by_type', service_type=s_type)
    else:
        initial_data = {}
        if hasattr(request.user, 'branch') and request.user.branch:
            initial_data['branch'] = request.user.branch
        form = TicketForm(service_type=s_type, initial=initial_data)

    return render(request, 'tickets/ticket_form.html', {
        'form': form,
        'service_type': s_type,
        'image_error': image_error,
    })


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)

    if request.method == 'POST':
        old_status = ticket.status
        old_status_display = ticket.get_status_display()
        status_changed = False

        if request.user.is_staff and 'status' in request.POST:
            new_status = request.POST.get('status')
            valid_statuses = [choice[0] for choice in Ticket.STATUS_CHOICES]
            if new_status in valid_statuses and new_status != old_status:
                ticket.status = new_status
                if not ticket.assigned_to and new_status in ['IN_PROGRESS', 'PENDING_PARTS', 'RESOLVED', 'CLOSED']:
                    ticket.assigned_to = request.user
                ticket.save()
                status_changed = True

        message_text = request.POST.get('message', '').strip()
        comment_files = request.FILES.getlist('comment_images')
        valid_files = [f for f in comment_files[:3] if f.size > 0]

        comment_obj = None
        if message_text or valid_files:
            comment_obj = TicketComment.objects.create(
                ticket=ticket,
                author=request.user,
                message=message_text if message_text else f"(แนบรูปภาพประกอบ {len(valid_files)} รูป)"
            )
            for f in valid_files:
                f.seek(0)
                TicketCommentImage.objects.create(comment=comment_obj, image=f)

        if status_changed or comment_obj is not None:
            notify_ticket_update(
                ticket=ticket,
                actor=request.user,
                old_status_display=old_status_display if status_changed else None,
                comment=comment_obj,
                image_count=len(valid_files),
                request=request
            )

        return redirect('ticket_detail', pk=ticket.pk)

    comment_form = TicketCommentForm()
    return render(request, 'tickets/ticket_detail.html', {
        'ticket': ticket,
        'comment_form': comment_form,
    })


@login_required
def ticket_print(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    return render(request, 'tickets/ticket_print.html', {'ticket': ticket})


@login_required
def export_tickets_csv(request):
    tickets = _get_filtered_tickets(request.user)
    month = request.GET.get('month', '')
    branch_id = request.GET.get('branch', '')
    service_type = request.GET.get('service_type', '')

    if month:
        try:
            year, m = month.split('-')
            tickets = tickets.filter(created_at__year=int(year), created_at__month=int(m))
        except ValueError:
            pass
    if branch_id:
        tickets = tickets.filter(branch_id=branch_id)
    if service_type in ['IT', 'BUILDING']:
        tickets = tickets.filter(service_type=service_type)

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="service_desk_report_{month or "all"}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'เลขที่ใบงาน', 'วันที่แจ้ง', 'สาขา', 'ประเภทงาน', 'หมวดหมู่',
        'หัวข้อปัญหา', 'สถานที่เกิดเหตุ', 'บริเวณที่เกิดเหตุ', 'อุปกรณ์/ครุภัณฑ์',
        'ความเร่งด่วน', 'สถานะ', 'ผู้แจ้งซ่อม', 'ช่างผู้รับผิดชอบ'
    ])

    for t in tickets:
        writer.writerow([
            t.id,
            timezone.localtime(t.created_at).strftime('%d/%m/%Y %H:%M'),
            str(t.branch) if t.branch else '-',
            'งานซ่อม IT' if t.service_type == 'IT' else 'งานซ่อมอาคาร',
            t.category.name if t.category else '-',
            t.title,
            str(t.location) if t.location else '-',
            str(t.area) if t.area else '-',
            str(t.asset) if t.asset else '-',
            t.get_priority_display(),
            t.get_status_display(),
            t.requester.get_full_name() or t.requester.username,
            (t.assigned_to.get_full_name() or t.assigned_to.username) if t.assigned_to else '-'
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
                        msg = (
                            "✅ บอท BD Service Desk เข้าร่วมกลุ่มเรียบร้อย!\n"
                            "รหัส Group ID ของกลุ่มนี้คือ:\n"
                            f"{group_id}"
                        )
                        send_line_reply(reply_token, msg)
                    elif event_type == 'message':
                        text = event.get('message', {}).get('text', '').strip().lower()
                        if text in ['groupid', 'id', 'เช็คไอดี']:
                            msg = (
                                "📌 รหัส Group ID ของกลุ่มนี้คือ:\n"
                                f"{group_id}"
                            )
                            send_line_reply(reply_token, msg)
        except Exception as e:
            print("LINE Webhook Error:", e)
    return HttpResponse("OK")
