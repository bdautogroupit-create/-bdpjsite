import csv
import json
import os
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q

from .models import Ticket, TicketImage, TicketComment, TicketCommentImage
from .forms import TicketForm, TicketCommentForm
from assets.models import Branch
from .line_notify import notify_new_ticket, notify_ticket_update, send_line_reply, send_daily_summary


def _get_allowed_branches(user):
    if hasattr(user, 'get_allowed_branches'):
        return user.get_allowed_branches()
    if user.is_superuser or user.is_staff:
        return Branch.objects.filter(is_active=True)
    user_branch = getattr(user, 'branch', None)
    if user_branch:
        return Branch.objects.filter(id=user_branch.id, is_active=True)
    return Branch.objects.none()


def _get_filtered_tickets(user):
    tickets = Ticket.objects.select_related(
        'branch', 'category', 'location', 'area', 'requester', 'assigned_to'
    ).filter(service_type='BUILDING').order_by('-created_at')

    if user.is_superuser or user.is_staff:
        return tickets

    allowed_branches = _get_allowed_branches(user)
    if allowed_branches.exists():
        return tickets.filter(Q(requester=user) | Q(branch__in=allowed_branches))
    return tickets.filter(requester=user)



@login_required
def dashboard(request):
    tickets = _get_filtered_tickets(request.user)
    branches = _get_allowed_branches(request.user)
    selected_branch = request.GET.get('branch', '')
    selected_status = request.GET.get('status', '')

    if selected_branch:
        tickets = tickets.filter(branch_id=selected_branch)

    total_count = tickets.count()
    open_count = tickets.filter(status='OPEN').count()
    progress_count = tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count()
    done_count = tickets.filter(status__in=['RESOLVED', 'CLOSED']).count()

    recent_qs = tickets
    if selected_status:
        recent_qs = recent_qs.filter(status=selected_status)

    recent_tickets = recent_qs[:8]
    current_month = datetime.now().strftime('%Y-%m')

    return render(request, 'tickets/dashboard.html', {
        'branches': branches,
        'selected_branch': selected_branch,
        'selected_status': selected_status,
        'status_choices': Ticket.STATUS_CHOICES,
        'current_month': current_month,
        'total_count': total_count,
        'open_count': open_count,
        'progress_count': progress_count,
        'done_count': done_count,
        'recent_tickets': recent_tickets,
    })


@login_required
def ticket_list(request):
    tickets = _get_filtered_tickets(request.user)
    branches = Branch.objects.filter(is_active=True)
    selected_branch = request.GET.get('branch', '')
    selected_status = request.GET.get('status', '')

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
        'page_title': "🏢 รายการแจ้งซ่อมอาคารและสถานที่",
        'branches': branches,
        'selected_branch': selected_branch,
        'selected_status': selected_status,
    })


@login_required
def ticket_create(request):
    allowed_branches = _get_allowed_branches(request.user)

    if request.method == 'POST':
        form = TicketForm(request.POST, request.FILES)
        if 'branch' in form.fields and allowed_branches.exists():
            form.fields['branch'].queryset = allowed_branches
        valid_files = [f for f in request.FILES.getlist('images') if f.size > 0]
        if len(valid_files) < 1:
            form.add_error(None, "กรุณาแนบรูปภาพประกอบอาการเสียอย่างน้อย 1 รูป (สูงสุด 5 รูป)")
        elif form.is_valid():
            ticket = form.save(commit=False)
            ticket.service_type = 'BUILDING'
            ticket.requester = request.user
            ticket.save()

            for f in valid_files[:5]:
                f.seek(0)
                TicketImage.objects.create(ticket=ticket, image=f)

            notify_new_ticket(ticket, request)
            return redirect('ticket_list')
    else:
        initial_data = {}
        if getattr(request.user, 'branch', None):
            initial_data['branch'] = request.user.branch
        elif allowed_branches.count() == 1:
            initial_data['branch'] = allowed_branches.first()
        form = TicketForm(initial=initial_data)
        if 'branch' in form.fields and allowed_branches.exists():
            form.fields['branch'].queryset = allowed_branches

    return render(request, 'tickets/ticket_form.html', {
        'form': form,
        'form_title': "🏢 เปิดใบแจ้งซ่อมอาคารและสถานที่",
    })



@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related('branch', 'category', 'location', 'area', 'requester', 'assigned_to'),
        pk=pk
    )

    if request.method == 'POST':
        if ticket.status == 'CLOSED' and not request.user.is_superuser:
            messages.error(request, 'ใบแจ้งซ่อมนี้ถูกปิดงานแล้ว ไม่สามารถแก้ไขหรือบันทึกเพิ่มเติมได้')
            return redirect('ticket_detail', pk=ticket.pk)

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
        Ticket.objects.select_related('branch', 'category', 'location', 'area', 'requester', 'assigned_to'),
        pk=pk
    )
    return render(request, 'tickets/ticket_print.html', {'ticket': ticket})


@login_required
def export_tickets_csv(request):
    tickets = _get_filtered_tickets(request.user)
    month_str = request.GET.get('month', '')
    branch_id = request.GET.get('branch', '')
    status_filter = request.GET.get('status', '').strip()

    if month_str:
        try:
            year_val, month_val = map(int, month_str.split('-'))
            tickets = tickets.filter(created_at__year=year_val, created_at__month=month_val)
        except ValueError:
            pass
    if branch_id:
        tickets = tickets.filter(branch_id=branch_id)
    if status_filter:
        tickets = tickets.filter(status=status_filter)

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    status_part = f"_{status_filter.lower()}" if status_filter else ""
    filename = f"building_service_tickets_{month_str or 'all'}{status_part}.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow([
        'เลขที่ใบงาน', 'วันที่แจ้ง', 'สาขา', 'หมวดหมู่งานอาคาร',
        'หัวข้อปัญหา', 'รายละเอียด', 'สถานที่เกิดเหตุ', 'บริเวณที่เกิดเหตุ',
        'ความเร่งด่วน', 'สถานะ', 'ผู้แจ้งซ่อม', 'ผู้รับผิดชอบ'
    ])

    for t in tickets:
        branch_name = f"{t.branch.code} - {t.branch.name}" if t.branch else "-"
        requester_name = f"{t.requester.first_name} {t.requester.last_name}".strip() or t.requester.username
        assigned_name = (f"{t.assigned_to.first_name} {t.assigned_to.last_name}".strip() or t.assigned_to.username) if t.assigned_to else "-"
        writer.writerow([
            f"#{t.ticket_code}",
            t.created_at.strftime('%Y-%m-%d %H:%M'),
            branch_name,
            t.category.name if t.category else "-",
            t.title,
            t.description,
            str(t.location) if t.location else "-",
            str(t.area) if t.area else "-",
            t.get_priority_display(),
            t.get_status_display(),
            requester_name,
            assigned_name,
        ])

    return response


@login_required
def send_summary_now(request):
    if request.user.is_staff:
        ok = send_daily_summary(request)
        if ok:
            messages.success(request, "ส่งสรุป Dashboard ประจำวันเข้ากลุ่ม LINE เรียบร้อยแล้ว")
        else:
            messages.error(request, "ไม่สามารถส่งสรุปเข้ากลุ่ม LINE ได้ กรุณาตรวจสอบค่า LINE_CHANNEL_ACCESS_TOKEN และ LINE_GROUP_ID_BUILDING")
    return redirect('dashboard')


def daily_line_summary(request):
    expected_key = os.environ.get("CRON_SECRET_KEY", "bdauto2026").strip()
    provided_key = request.GET.get("key", "").strip()
    if provided_key != expected_key:
        return HttpResponse("Forbidden", status=403)
    ok = send_daily_summary(request)
    return HttpResponse("OK" if ok else "LINE send failed", status=200 if ok else 500)


daily_summary_cron = daily_line_summary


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
                            f"✅ บอท Building Service Desk เข้าร่วมกลุ่มเรียบร้อย!\nรหัส Group ID ของกลุ่มนี้คือ:\n{group_id}"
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
