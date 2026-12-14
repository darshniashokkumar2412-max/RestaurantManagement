from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views, views

router = DefaultRouter()
router.register(r'categories', api_views.CategoryViewSet, basename='api-category')
router.register(r'menu-items', api_views.MenuItemViewSet, basename='api-menuitem')
router.register(r'inventory', api_views.InventoryItemViewSet, basename='api-inventory')
router.register(r'tables', api_views.RestaurantTableViewSet, basename='api-table')
router.register(r'orders', api_views.OrderViewSet, basename='api-order')
router.register(r'reservations', api_views.ReservationViewSet, basename='api-reservation')

urlpatterns = [
    # Web views
    path('', views.dashboard_view, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('menu/', views.menu_view, name='menu'),
    path('orders/', views.orders_view, name='orders'),
    path('tables/', views.tables_view, name='tables'),
    path('inventory/', views.inventory_view, name='inventory'),
    path('reservations/', views.reservations_view, name='reservations'),

    # REST APIs
    path('api/', include(router.urls)),
    path('api/dashboard/', api_views.DashboardStatsAPIView.as_view(), name='api-dashboard'),
    path('api/me/', api_views.CurrentUserAPIView.as_view(), name='api-me'),
]
