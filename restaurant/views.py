from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from .permissions import get_user_role, is_admin_user


def _page_context(request, page_key, page_title, page_subtitle):
    return {
        'page_key': page_key,
        'page_title': page_title,
        'page_subtitle': page_subtitle,
        'user_role': get_user_role(request.user),
        'is_admin': is_admin_user(request.user),
        'display_name': request.user.get_full_name() or request.user.username,
    }


@require_http_methods(['GET', 'POST'])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    error_message = ''
    next_url = request.GET.get('next') or request.POST.get('next') or '/'

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        if not username or not password:
            error_message = 'Please enter both username and password.'
        else:
            user = authenticate(request, username=username, password=password)
            if user is not None and user.is_active:
                login(request, user)
                if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    next_url = '/'
                return redirect(next_url)
            error_message = 'Invalid username or password. Please try again.'

    return render(
        request,
        'restaurant/login.html',
        {
            'error_message': error_message,
            'next': next_url,
        },
    )


@require_http_methods(['POST'])
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out safely.')
    return redirect('login')


@login_required
def dashboard_view(request):
    ctx = _page_context(
        request,
        'dashboard',
        'Operations Dashboard',
        'Live kitchen performance, table floor status, and pantry alerts',
    )
    return render(request, 'restaurant/dashboard.html', ctx)


@login_required
def menu_view(request):
    ctx = _page_context(
        request,
        'menu',
        'Menu Management',
        'Curate dishes, categories, pricing, and recipe ingredient links',
    )
    return render(request, 'restaurant/menu.html', ctx)


@login_required
def orders_view(request):
    ctx = _page_context(
        request,
        'orders',
        'Order Management',
        'Create multi-item customer orders, track kitchen stages, and review history',
    )
    return render(request, 'restaurant/orders.html', ctx)


@login_required
def tables_view(request):
    ctx = _page_context(
        request,
        'tables',
        'Table Floor Plan',
        'Monitor seating availability across dining zones and prevent conflicts',
    )
    return render(request, 'restaurant/tables.html', ctx)


@login_required
def inventory_view(request):
    ctx = _page_context(
        request,
        'inventory',
        'Inventory & Pantry',
        'Track ingredient levels, restock supplies, and monitor low-stock alerts',
    )
    return render(request, 'restaurant/inventory.html', ctx)


@login_required
def reservations_view(request):
    ctx = _page_context(
        request,
        'reservations',
        'Reservations',
        'Schedule guest bookings with automatic time-slot and capacity conflict checks',
    )
    return render(request, 'restaurant/reservations.html', ctx)
