from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import RegisterForm, LoginForm, ProfileForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Welcome to DevFlow, {user.display_name}!')
        return redirect('dashboard')
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        next_url = request.GET.get('next', 'dashboard')
        return redirect(next_url)
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def profile_view(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated.')
        return redirect('profile')
    return render(request, 'accounts/profile.html', {'form': form})


from django.http import JsonResponse

def theme_toggle(request):
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        new_theme = data.get('theme', 'dark')
        if request.user.is_authenticated:
            request.user.theme = new_theme
            request.user.save(update_fields=['theme'])
        
        # AJAX call → just return OK
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'ok', 'theme': request.user.theme if request.user.is_authenticated else new_theme})
    
    # Fallback: old redirect behavior (non-JS)
    if request.user.is_authenticated:
        request.user.theme = 'light' if request.user.theme == 'dark' else 'dark'
        request.user.save(update_fields=['theme'])
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))