from django.contrib import admin
from .models import (
    Category,
    InventoryItem,
    MenuItem,
    MenuItemIngredient,
    Order,
    OrderItem,
    Reservation,
    RestaurantTable,
)


class MenuItemIngredientInline(admin.TabularInline):
    model = MenuItemIngredient
    extra = 1


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('unit_price', 'line_total')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'display_order', 'created_at')
    ordering = ('display_order', 'name')


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_available', 'prep_time_minutes')
    list_filter = ('category', 'is_available')
    search_fields = ('name', 'description')
    inlines = [MenuItemIngredientInline]


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'quantity', 'unit', 'reorder_level', 'last_updated')
    list_filter = ('category',)
    search_fields = ('name', 'sku')


@admin.register(RestaurantTable)
class RestaurantTableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'capacity', 'location', 'status')
    list_filter = ('location', 'status')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'order_type', 'table', 'customer_name', 'status', 'total_amount', 'created_at')
    list_filter = ('status', 'order_type', 'created_at')
    search_fields = ('order_number', 'customer_name')
    inlines = [OrderItemInline]


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'table', 'party_size', 'reservation_date', 'reservation_time', 'status')
    list_filter = ('status', 'reservation_date')
    search_fields = ('customer_name', 'customer_phone')
