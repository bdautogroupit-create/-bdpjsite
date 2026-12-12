from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Ticket, TicketComment
from .forms import TicketForm
from assets.models import Branch

@login_required
def dashboard(request):
    tickets = Ticket.objects.all()
    branches = Branch.objects.filter(is_active=True)
    selected_branch = request.GET.get('branch', '')

    if selected_branch:
        tickets = tickets.filter(branch_id=selected_branch)

    context = {
        'total_tickets': tickets.count(),
        'pending_tickets': tickets.filter(status='PENDING').count(),
        'in_progress_tickets': tickets.filter(status='IN_PROGRESS').count(),
        'completed_tickets': tickets.filter(status='COMPLETED').count(),
        'it_tickets': tickets.filter(service_type='IT').count(),
        'building_tickets': tickets.filter(service_type='BUILDING').count(),
        'recent_tickets': tickets.select_related('branch', 'category', 'location').order_by('-created_at')[:10],
        'branches': branches,
        'selected_branch': selected_branch,
    }
    return render(request, 'tickets/dashboard.html', context)

@login_required
def ticket_list(request):
    tickets = Ticket.objects.select_related('branch', 'category', 'location', 'requester').order_by('-created_at')
    branches = Branch.objects.filter(is_active=True)
    selected_branch = request.GET.get('branch', '')
    selected_status = request.GET.get('status', '')

    if selected_branch:
        tickets = tickets.filter(branch_id=selected_branch)
    if selected_status:
        tickets = tickets.filter(status=selected_status)

    context = {
        'tickets': tickets,
        'branches': branches,
        'selected_branch': selected_branch,
        'selected_status': selected_status,
    }
    return render(request, 'tickets/ticket_list.html', context)
