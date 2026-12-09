from django import forms
from .models import Ticket, Category, TicketComment
from assets.models import Branch, Location, Asset

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['branch', 'category', 'title', 'description', 'location', 'asset', 'priority', 'image']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'ระบุอาการเสียสั้นๆ เช่น เปิดคอมไม่ติด, แอร์ไม่เย็น'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'อธิบายรายละเอียดเพิ่มเติม...'}),
        }

    def __init__(self, *args, **kwargs):
        service_type = kwargs.pop('service_type', None)
        super().__init__(*args, **kwargs)
        
        if 'branch' in self.fields:
            self.fields['branch'].queryset = Branch.objects.filter(is_active=True)
            self.fields['branch'].empty_label = "-- เลือกสาขา --"
            self.fields['branch'].required = True

        if service_type:
            if 'category' in self.fields:
                self.fields['category'].queryset = Category.objects.filter(service_type=service_type)
            if 'asset' in self.fields:
                self.fields['asset'].queryset = Asset.objects.filter(asset_type=service_type)

        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'


class TicketCommentForm(forms.ModelForm):
    class Meta:
        model = TicketComment
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={
                'rows': 3,
                'class': 'form-control',
                'placeholder': 'พิมพ์ข้อความหรือบันทึกการดำเนินการซ่อม...'
            }),
        }
