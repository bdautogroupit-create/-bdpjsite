from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

class EmployeeRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=100, required=True, label="ชื่อจริง")
    last_name = forms.CharField(max_length=100, required=True, label="นามสกุล")
    email = forms.EmailField(required=False, label="อีเมล (ถ้ามี)")

    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'employee_id', 'department', 'phone', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'
