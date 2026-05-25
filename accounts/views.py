from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import RegisterForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect

def register_view(request):
    if request.user.is_authenticated:
        return redirect('overview')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Hesabınız oluşturuldu. Giriş yapabilirsiniz.')
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def account_view(request):
    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':
        if 'change_password' in request.POST:
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Şifreniz başarıyla güncellendi.')
                return redirect('account')
            else:
                messages.error(request, 'Şifre güncellenemedi. Lütfen kontrol edin.')

        elif 'update_profile' in request.POST:
            email = request.POST.get('email', '')
            first_name = request.POST.get('first_name', '')
            last_name = request.POST.get('last_name', '')
            request.user.email = email
            request.user.first_name = first_name
            request.user.last_name = last_name
            request.user.save()
            messages.success(request, 'Profil bilgileriniz güncellendi.')
            return redirect('account')

    from datasets.models import Dataset
    datasets = Dataset.objects.filter(user=request.user)
    total_rows = sum(d.row_count for d in datasets)
    total_cols = sum(d.column_count for d in datasets)

    return render(request, 'accounts/account.html', {
        'password_form': password_form,
        'total_datasets': datasets.count(),
        'total_rows': total_rows,
        'total_columns': total_cols,
    })
