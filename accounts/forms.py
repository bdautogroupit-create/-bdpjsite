from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()

class EmployeeRegisterForm(UserCreationForm):
    username = forms.CharField(
        label='รหัสพนักงาน (ใช้สำหรับเข้าสู่ระบบ)',
        max_length=50,
        widget=forms.TextInput(attrs={'placeholder': 'เช่น EMP001'})
    )
    first_name = forms.CharField(
        label='ชื่อ',
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'ระบุชื่อจริง'})
    )
    last_name = forms.CharField(
        label='นามสกุล',
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'ระบุนามสกุล'})
    )
    email = forms.EmailField(
        label='อีเมล (สำหรับรับแจ้งเตือนงานซ่อม)',
        required=False,
        widget=forms.EmailInput(attrs={'placeholder': 'name@company.com'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')
