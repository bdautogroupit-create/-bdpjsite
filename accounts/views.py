from django.shortcuts import render, redirect
from django.contrib.auth import login
from .forms import EmployeeRegistrationForm

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = EmployeeRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'USER'
            user.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = EmployeeRegistrationForm()

    return render(request, 'registration/register.html', {'form': form})
