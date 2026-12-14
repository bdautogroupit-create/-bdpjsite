import csv
import json
from django.http import HttpResponse
from django.utils import timezone
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from .models import Ticket, TicketImage, TicketCommentImage
from .forms import TicketForm, TicketCommentForm
from .line_notify import (
    notify_new_ticket,
    notify_ticket_status_update,
    notify_new_comment,
    send_line_reply,
)
from assets.models import Branch

def _get_filtered_tickets(user):
    tickets = Ticket.objects.select_related('branch', 'category', 'location', 'area', 'asset', 'requester', 'assigned_to').all().order_by('-created_at')
    if user.role == 'IT_TECH':
        tickets = tickets.filter(service_type='IT')
    elif user.role == 'MAINT_TECH':
        tickets = tickets.filter(service_type='BUILDING')
    elif user.role == 'USER' and not user.is_superuser:
        tickets = tickets.filter(requester=user)
    return tickets

@login_required
def dashboard(request):
    tickets = _get_filtered_tickets(request.user)
    branches = Branch.objects.filter(is_active=True)
    selected_branch = request.GET.get('branch', '')

    if selected_branch:
        tickets = tickets.filter(branch_id=selected_branch)

    it_tickets = tickets.filter(service_type='IT')
    bd_tickets = tickets.filter(service_type='BUILDING')

    context = {
        'total_count': tickets.count(),
        'open_count': tickets.filter(status='OPEN').count(),
        'progress_count': tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count(),
        'done_count': tickets.filter(status__in=['RESOLVED', 'CLOSED']).count(),
        'it_total': it_tickets.count(),
        'it_open': it_tickets.filter(status='OPEN').count(),
        'it_progress': it_tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count(),
        'it_done': it_tickets.filter(status__in=['RESOLVED', 'CLOSED']).count(),
        'bd_total': bd_tickets.count(),
        'bd_open': bd_tickets.filter(status='OPEN').count(),
        'bd_progress': bd_tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count(),
        'bd_done': bd_tickets.filter(status__in=['RESOLVED', 'CLOSED']).count(),
        'recent_tickets': tickets[:5],
        'current_month': timezone.localdate().strftime('%Y-%m'),
        'branches': branches,
        'selected_branch': selected_branch,
    }
    return render(request, 'tickets/dashboard.html', context)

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
        return redirect('ticket_list')

    form_title = "💻 แบบฟอร์มแจ้งซ่อมงาน IT" if s_type == 'IT' else "🏢 แบบฟอร์มแจ้งซ่อมอาคาร / สถานที่"

    if request.method == 'POST':
        form = TicketForm(request.POST, request.FILES, service_type=s_type)
        files = request.FILES.getlist('images')

        image_error = None
        if s_type == 'IT' and (len(files) < 1 or len(files) > 3):
            image_error = "งานแจ้งซ่อม IT กรุณาแนบรูปภาพประกอบอย่างน้อย 1 รูป และไม่เกิน 3 รูป"
        elif s_type == 'BUILDING' and (len(files) < 3 or len(files) > 5):
            image_error = "งานแจ้งซ่อมอาคาร กรุณาแนบรูปภาพประกอบอย่างน้อย 3 รูป และไม่เกิน 5 รูป"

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
        form = TicketForm(service_type=s_type)

    return render(request, 'tickets/ticket_form.html', {
        'form': form,
        'form_title': form_title,
        'service_type': s_type
    })

@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    comment_form = TicketCommentForm()

    if request.method == 'POST':
        if 'update_status' in request.POST:
            new_status = request.POST.get('status')
            if new_status and new_status != ticket.status:
                old_status_display = ticket.get_status_display()
                ticket.status = new_status
                if not ticket.assigned_to:
                    ticket.assigned_to = request.user
                ticket.save()
                notify_ticket_status_update(ticket, old_status_display, request.user, request)
            return redirect('ticket_detail', pk=ticket.pk)

        elif 'add_comment' in request.POST:
            comment_form = TicketCommentForm(request.POST, request.FILES)
            comment_files = request.FILES.getlist('comment_images')
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.ticket = ticket
                comment.author = request.user
                comment.save()

                saved_img_count = 0
                for f in comment_files[:3]:
                    if f.size > 0:
                        f.seek(0)
                        TicketCommentImage.objects.create(comment=comment, image=f)
                        saved_img_count += 1

                notify_new_comment(ticket, comment, saved_img_count, request)
                return redirect('ticket_detail', pk=ticket.pk)

    comments = ticket.comments.all()
    return render(request, 'tickets/ticket_detail.html', {
        'ticket': ticket,
        'status_choices': Ticket.STATUS_CHOICES,
        'comments': comments,
        'comment_form': comment_form,
    })

@login_required
def ticket_print(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    comments = ticket.comments.all()
    return render(request, 'tickets/ticket_print.html', {
        'ticket': ticket,
        'comments': comments,
    })

@login_required
def export_tickets_csv(request):
    tickets = _get_filtered_tickets(request.user)
    service_type = request.GET.get('service_type')
    month_str = request.GET.get('month')
    branch_id = request.GET.get('branch')

    filename_parts = ["service_desk_report"]
    if branch_id:
        tickets = tickets.filter(branch_id=branch_id)
        branch_obj = Branch.objects.filter(id=branch_id).first()
        if branch_obj:
            filename_parts.append(branch_obj.code.lower())

    if service_type in ['IT', 'BUILDING']:
        tickets = tickets.filter(service_type=service_type)
        filename_parts.append(service_type.lower())

    if month_str and '-' in month_str:
        try:
            year, month = map(int, month_str.split('-'))
            tickets = tickets.filter(created_at__year=year, created_at__month=month)
            filename_parts.append(month_str)
        except ValueError:
            pass

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="{"_".join(filename_parts)}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'เลขที่ใบงาน', 'สาขา', 'ประเภทบริการ', 'หมวดหมู่', 'หัวข้อปัญหา', 'รายละเอียดอาการเสีย',
        'สถานที่เกิดเหตุ', 'บริเวณที่เกิดเหตุ', 'อุปกรณ์/ครุภัณฑ์', 'ความเร่งด่วน', 'สถานะงาน',
        'ผู้แจ้งซ่อม', 'ช่างผู้รับผิดชอบ', 'วันที่แจ้งซ่อม', 'อัปเดตล่าสุด'
    ])

    for t in tickets:
        requester_name = f"{t.requester.first_name} {t.requester.last_name}".strip() or t.requester.username
        tech_name = "-"
        if t.assigned_to:
            tech_name = f"{t.assigned_to.first_name} {t.assigned_to.last_name}".strip() or t.assigned_to.username

        writer.writerow([
            f"#{t.id}",
            str(t.branch) if t.branch else "-",
            t.get_service_type_display(),
            t.category.name if t.category else "-",
            t.title,
            t.description,
            str(t.location) if t.location else "-",
            str(t.area) if t.area else "-",
            str(t.asset) if t.asset else "-",
            t.get_priority_display(),
            t.get_status_display(),
            requester_name,
            tech_name,
            timezone.localtime(t.created_at).strftime('%d/%m/%Y %H:%M'),
            timezone.localtime(t.updated_at).strftime('%d/%m/%Y %H:%M'),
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
