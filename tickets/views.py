from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Ticket
from .forms import TicketForm, TicketCommentForm

def _get_accessible_tickets(user):
    tickets = Ticket.objects.all().order_by('-created_at')
    if user.role == 'IT_TECH':
        return tickets.filter(service_type='IT')
    elif user.role == 'MAINT_TECH':
        return tickets.filter(service_type='BUILDING')
    elif user.role == 'USER' and not user.is_superuser:
        return tickets.filter(requester=user)
    return tickets

@login_required
def dashboard(request):
    tickets = _get_accessible_tickets(request.user)
    
    total_count = tickets.count()
    open_count = tickets.filter(status='OPEN').count()
    in_progress_count = tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count()
    resolved_count = tickets.filter(status__in=['RESOLVED', 'CLOSED']).count()
    
    it_tickets = tickets.filter(service_type='IT')
    it_stats = {
        'total': it_tickets.count(),
        'open': it_tickets.filter(status='OPEN').count(),
        'in_progress': it_tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count(),
        'resolved': it_tickets.filter(status__in=['RESOLVED', 'CLOSED']).count(),
    }
    
    bd_tickets = tickets.filter(service_type='BUILDING')
    bd_stats = {
        'total': bd_tickets.count(),
        'open': bd_tickets.filter(status='OPEN').count(),
        'in_progress': bd_tickets.filter(status__in=['IN_PROGRESS', 'PENDING_PARTS']).count(),
        'resolved': bd_tickets.filter(status__in=['RESOLVED', 'CLOSED']).count(),
    }
    
    recent_tickets = tickets[:5]
    
    return render(request, 'tickets/dashboard.html', {
        'total_count': total_count,
        'open_count': open_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
        'it_stats': it_stats,
        'bd_stats': bd_stats,
        'recent_tickets': recent_tickets,
    })

@login_required
def ticket_list(request, service_type=None):
    tickets = _get_accessible_tickets(request.user)

    page_title = "รายการใบแจ้งซ่อมทั้งหมด"
    if service_type == 'IT':
        tickets = tickets.filter(service_type='IT')
        page_title = "💻 รายการแจ้งซ่อม IT"
    elif service_type == 'BUILDING':
        tickets = tickets.filter(service_type='BUILDING')
        page_title = "🏢 รายการแจ้งซ่อมอาคารและสถานที่"

    return render(request, 'tickets/ticket_list.html', {
        'tickets': tickets,
        'current_type': service_type,
        'page_title': page_title
    })

@login_required
def ticket_create(request, service_type):
    s_type = service_type.upper()
    if s_type not in ['IT', 'BUILDING']:
        return redirect('ticket_list')

    form_title = "💻 แบบฟอร์มแจ้งซ่อมงาน IT" if s_type == 'IT' else "🏢 แบบฟอร์มแจ้งซ่อมอาคาร / สถานที่"

    if request.method == 'POST':
        form = TicketForm(request.POST, request.FILES, service_type=s_type)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.requester = request.user
            ticket.service_type = s_type
            ticket.save()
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
            if new_status:
                ticket.status = new_status
                if not ticket.assigned_to:
                    ticket.assigned_to = request.user
                ticket.save()
                return redirect('ticket_detail', pk=ticket.pk)

        elif 'add_comment' in request.POST:
            comment_form = TicketCommentForm(request.POST)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.ticket = ticket
                comment.author = request.user
                comment.save()
                return redirect('ticket_detail', pk=ticket.pk)

    comments = ticket.comments.all()
    return render(request, 'tickets/ticket_detail.html', {
        'ticket': ticket,
        'status_choices': Ticket.STATUS_CHOICES,
        'comments': comments,
        'comment_form': comment_form,
    })
