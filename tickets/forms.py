from django import forms
from .models import Ticket, Category, TicketComment
from assets.models import Branch, Location, Area

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['branch', 'category', 'title', 'description', 'location', 'area', 'priority']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'ระบุอาการเสียสั้นๆ เช่น หลอดไฟดับ, ก๊อกน้ำรั่ว, ประตูปิดไม่สนิท'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'อธิบายรายละเอียดอาการเสียเพิ่มเติม...'}),
        }

    def __init__(self, *args, **kwargs):
        kwargs.pop('service_type', None)
        super().__init__(*args, **kwargs)

        if 'branch' in self.fields:
            self.fields['branch'].queryset = Branch.objects.filter(is_active=True)
            self.fields['branch'].empty_label = "-- เลือกสาขา --"
            self.fields['branch'].required = True

        if 'category' in self.fields:
            self.fields['category'].queryset = Category.objects.all()
            self.fields['category'].empty_label = "-- เลือกหมวดหมู่งานอาคาร --"
            self.fields['category'].required = True

        if 'location' in self.fields:
            self.fields['location'].empty_label = "-- เลือกสถานที่ --"

        if 'area' in self.fields:
            self.fields['area'].empty_label = "-- เลือกบริเวณ --"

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
                'placeholder': 'พิมพ์รายละเอียดการดำเนินการ หรือข้อความเพิ่มเติม...'
            })
        }
