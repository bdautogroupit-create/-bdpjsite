import csv
import json
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt
from .models import Ticket, TicketImage, TicketCommentImage
from .forms import TicketForm, TicketCommentForm
from .line_notify import notify_new_ticket, notify_ticket_status_update, notify_new_comment, send_line_reply
from assets.models import Branch


def _get_filtered_tickets(user):
    tickets = Ticket.objects.select_related('branch', 'category', 'location', 'area', 'asset', 'requester', 'assigned_to').all().order_by('-created_at')
    if user.is_superuser or user.role == 'MANAGER':
        return tickets
    if user.role == 'IT_STAFF':
        return tickets.filter(service_type='IT')
    if user.role == 'BUILDING_STAFF':
        return tickets.filter(service_type='BUILDING')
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
        'branches': branches,
        'selected_branch': selected_branch,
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
    form_title = "💻 แบบฟอร์มแจ้งซ่อมงาน IT" if s_type == 'IT' else "🏢 แบบฟอร์มแจ้งซ่อมงานอาคารและสถานที่"
    min_images = 1 if s_type == 'IT' else 3
    max_images = 3 if s_type == 'IT' else 5

    if request.method == 'POST':
        form = TicketForm(request.POST, request.FILES, service_type=s_type)
        files = request.FILES.getlist('images')

        image_error = None
        if len(files) < min_images:
            image_error = f"งานแจ้งซ่อมประเภทนี้จำเป็นต้องแนบรูปภาพอย่างน้อย {min_images} รูป (สูงสุด {max_images} รูป)"
        elif len(files) > max_images:
            image_error = f"สามารถแนบรูปภาพได้สูงสุด {max_images} รูปเท่านั้น"

        if image_error:
            form.add_error(None, image_error)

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
        if getattr(request.user, 'branch', None):
            initial_data['branch'] = request.user.branch
        form = TicketForm(service_type=s_type, initial=initial_data)

    return render(request, 'tickets/ticket_form.html', {
        'form': form,
        'form_title': form_title,
        'service_type': s_type,
        'min_images': min_images,
        'max_images': max_images,
    })


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)

    if request.method == 'POST' and 'submit_action' in request.POST:
        old_status = ticket.status
        old_status_display = ticket.get_status_display()
        status_changed = False

        if request.user.is_staff and 'status' in request.POST:
            new_status = request.POST.get('status')
            valid_statuses = dict(Ticket.STATUS_CHOICES).keys()
            if new_status in valid_statuses and new_status != old_status:
                ticket.status = new_status
                if not ticket.assigned_to and new_status in ['IN_PROGRESS', 'PENDING_PARTS', 'RESOLVED']:
                    ticket.assigned_to = request.user
                ticket.save()
                status_changed = True

        message_text = request.POST.get('message', '').strip()
        comment_files = [f for f in request.FILES.getlist('comment_images') if f.size > 0]

        if message_text or comment_files:
            comment_form = TicketCommentForm(request.POST, request.FILES)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.ticket = ticket
                comment.author = request.user
                comment.save()

                saved_img_count = 0
                for f in comment_files[:3]:
                    f.seek(0)
                    TicketCommentImage.objects.create(comment=comment, image=f)
                    saved_img_count += 1

                notify_new_comment(
                    ticket,
                    comment,
                    image_count=saved_img_count,
                    request=request,
                    old_status_display=old_status_display if status_changed else None
                )
        elif status_changed:
            notify_ticket_status_update(ticket, old_status_display, request.user, request)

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
    month_str = request.GET.get('month', '')
    service_type = request.GET.get('service_type', '')
    branch_id = request.GET.get('branch', '')

    filename = "service_desk_report_all.csv"
    if month_str:
        try:
            year, month = map(int, month_str.split('-'))
            tickets = tickets.filter(created_at__year=year, created_at__month=month)
            filename = f"service_desk_report_{year}_{month:02d}.csv"
        except ValueError:
            pass

    if branch_id:
        tickets = tickets.filter(branch_id=branch_id)
        branch_obj = Branch.objects.filter(id=branch_id).first()
        if branch_obj:
            filename = filename.replace(".csv", f"_{branch_obj.code}.csv")

    if service_type in ['IT', 'BUILDING']:
        tickets = tickets.filter(service_type=service_type)
        filename = filename.replace(".csv", f"_{service_type}.csv")

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('﻿')

    writer = csv.writer(response)
    writer.writerow([
        'เลขที่ใบงาน', 'สาขา', 'ประเภทงาน', 'หมวดหมู่', 'หัวข้อปัญหา', 'รายละเอียด',
        'สถานที่เกิดเหตุ', 'บริเวณที่เกิดเหตุ', 'อุปกรณ์/ครุภัณฑ์', 'ความเร่งด่วน', 'สถานะปัจจุบัน',
        'ผู้แจ้งซ่อม', 'ช่างผู้รับผิดชอบ', 'วันที่แจ้งซ่อม'
    ])

    for t in tickets:
        branch_name = f"{t.branch.code} - {t.branch.name}" if t.branch else "-"
        requester_name = f"{t.requester.first_name} {t.requester.last_name}".strip() or t.requester.username
        assigned_name = (f"{t.assigned_to.first_name} {t.assigned_to.last_name}".strip() or t.assigned_to.username) if t.assigned_to else "ยังไม่ระบุ"

        writer.writerow([
            f"#{t.id}",
            branch_name,
            "งานซ่อม IT" if t.service_type == 'IT' else "งานซ่อมอาคาร",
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
            t.created_at.strftime('%d/%m/%Y %H:%M')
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
                            f"✅ บอท BD Service Desk เข้าร่วมกลุ่มเรียบร้อย!
รหัส Group ID ของกลุ่มนี้คือ:
{group_id}"
                        )
                    elif event_type == 'message':
                        text = event.get('message', {}).get('text', '').strip().lower()
                        if text in ['groupid', 'id', 'เช็คไอดี']:
                            send_line_reply(
                                reply_token,
                                f"📌 รหัส Group ID ของกลุ่มนี้คือ:
{group_id}"
                            )
        except Exception as e:
            print("LINE Webhook Error:", e)
    return HttpResponse("OK")
