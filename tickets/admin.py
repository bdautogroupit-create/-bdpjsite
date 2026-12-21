from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Ticket, TicketImage, TicketComment, TicketCommentImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


class TicketImageInline(admin.TabularInline):
    model = TicketImage
    extra = 1
    readonly_fields = ('image_preview', 'uploaded_at')

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<a href="{}" target="_blank"><img src="{}" style="max-height: 100px; border-radius: 4px;" /></a>',
                obj.image.url, obj.image.url
            )
        return "-"
    image_preview.short_description = "ตัวอย่างรูปภาพ"


class TicketCommentInline(admin.TabularInline):
    model = TicketComment
    extra = 0


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_no', 'title', 'branch', 'category', 'location', 'area', 'priority', 'status', 'requester', 'assigned_to', 'created_at')
    list_filter = ('status', 'priority', 'branch', 'category')
    search_fields = ('ticket_no', 'title', 'description', 'requester__username')
    list_editable = ('status', 'assigned_to')
    readonly_fields = ('ticket_no',)
    inlines = [TicketImageInline, TicketCommentInline]


class TicketCommentImageInline(admin.TabularInline):
    model = TicketCommentImage
    extra = 0
    readonly_fields = ('image_preview', 'uploaded_at')

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<a href="{}" target="_blank"><img src="{}" style="max-height: 80px; border-radius: 4px;" /></a>',
                obj.image.url, obj.image.url
            )
        return "-"
    image_preview.short_description = "ตัวอย่างรูปภาพ"


@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'author', 'message', 'created_at')
    list_filter = ('created_at',)
    inlines = [TicketCommentImageInline]
