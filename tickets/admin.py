from django.contrib import admin
from .models import Category, Ticket, TicketComment

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'service_type')
    list_filter = ('service_type',)

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'service_type', 'category', 'location', 'priority', 'status', 'requester', 'assigned_to', 'created_at')
    list_filter = ('service_type', 'status', 'priority', 'category')
    search_fields = ('title', 'description', 'requester__username')
    list_editable = ('status', 'assigned_to')

@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'author', 'message', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('message', 'author__username', 'ticket__title')
