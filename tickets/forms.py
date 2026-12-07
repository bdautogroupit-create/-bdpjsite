from django import forms
from .models import Ticket, Category, TicketComment
from assets.models import Asset

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['category', 'title', 'description', 'location', 'asset', 'priority', 'image']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ระบุอาการเสียสั้นๆ เช่น เปิดคอมไม่ติด, แอร์ไม่เย็น'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'อธิบายรายละเอียดเพิ่มเติม...'}),
            'location': forms.Select(attrs={'class': 'form-select'}),
            'asset': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        service_type = kwargs.pop('service_type', None)
        super().__init__(*args, **kwargs)
        
        if service_type:
            self.fields['category'].queryset = Category.objects.filter(service_type=service_type)
            self.fields['asset'].queryset = Asset.objects.filter(category_type=service_type)

class TicketCommentForm(forms.ModelForm):
    class Meta:
        model = TicketComment
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'พิมพ์ข้อความสอบถามเพิ่มเติม อัปเดตความคืบหน้า หรือแจ้งการเบิกอะไหล่...'
            }),
        }
