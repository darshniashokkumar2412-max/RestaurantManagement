from datetime import datetime, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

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
from .services import deduct_inventory_for_items, restore_inventory_for_order, sync_table_status_for_order


class CategorySerializer(serializers.ModelSerializer):
    item_count = serializers.IntegerField(source='menu_items.count', read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'icon', 'display_order', 'item_count', 'created_at']
        read_only_fields = ['id', 'created_at']


class InventoryItemSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)
    stock_status = serializers.CharField(read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = InventoryItem
        fields = [
            'id',
            'name',
            'sku',
            'category',
            'category_display',
            'quantity',
            'unit',
            'reorder_level',
            'cost_per_unit',
            'is_low_stock',
            'stock_status',
            'last_updated',
        ]
        read_only_fields = ['id', 'last_updated']


class MenuItemIngredientSerializer(serializers.ModelSerializer):
    inventory_item_name = serializers.CharField(source='inventory_item.name', read_only=True)
    inventory_unit = serializers.CharField(source='inventory_item.unit', read_only=True)

    class Meta:
        model = MenuItemIngredient
        fields = ['id', 'inventory_item', 'inventory_item_name', 'inventory_unit', 'quantity_required']


class IngredientLinkInputSerializer(serializers.Serializer):
    inventory_item = serializers.PrimaryKeyRelatedField(queryset=InventoryItem.objects.all())
    quantity_required = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.01'),
    )


class MenuItemSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    ingredients = MenuItemIngredientSerializer(many=True, read_only=True)
    ingredient_links = IngredientLinkInputSerializer(many=True, write_only=True, required=False)

    class Meta:
        model = MenuItem
        fields = [
            'id',
            'name',
            'category',
            'category_name',
            'description',
            'price',
            'is_available',
            'illustration',
            'prep_time_minutes',
            'ingredients',
            'ingredient_links',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_ingredient_links(self, value):
        seen = set()
        for link in value:
            inv_id = link['inventory_item'].id
            if inv_id in seen:
                raise serializers.ValidationError('Duplicate inventory ingredient in recipe.')
            seen.add(inv_id)
        return value

    @transaction.atomic
    def create(self, validated_data):
        links = validated_data.pop('ingredient_links', [])
        menu_item = super().create(validated_data)
        for link in links:
            MenuItemIngredient.objects.create(
                menu_item=menu_item,
                inventory_item=link['inventory_item'],
                quantity_required=link['quantity_required'],
            )
        return menu_item

    @transaction.atomic
    def update(self, instance, validated_data):
        links = validated_data.pop('ingredient_links', None)
        menu_item = super().update(instance, validated_data)
        if links is not None:
            menu_item.ingredients.all().delete()
            for link in links:
                MenuItemIngredient.objects.create(
                    menu_item=menu_item,
                    inventory_item=link['inventory_item'],
                    quantity_required=link['quantity_required'],
                )
        return menu_item


class RestaurantTableSerializer(serializers.ModelSerializer):
    location_display = serializers.CharField(source='get_location_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    active_orders_count = serializers.SerializerMethodField()
    upcoming_reservations_count = serializers.SerializerMethodField()

    class Meta:
        model = RestaurantTable
        fields = [
            'id',
            'table_number',
            'capacity',
            'location',
            'location_display',
            'status',
            'status_display',
            'notes',
            'active_orders_count',
            'upcoming_reservations_count',
        ]

    def get_active_orders_count(self, obj):
        return obj.orders.filter(status__in=['pending', 'preparing', 'ready']).count()

    def get_upcoming_reservations_count(self, obj):
        today = timezone.localdate()
        return obj.reservations.filter(
            reservation_date__gte=today,
            status__in=['confirmed', 'seated'],
        ).count()


class OrderItemSerializer(serializers.ModelSerializer):
    menu_item_name = serializers.CharField(source='menu_item.name', read_only=True)
    illustration = serializers.CharField(source='menu_item.illustration', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'menu_item', 'menu_item_name', 'illustration', 'quantity', 'unit_price', 'line_total']
        read_only_fields = ['id', 'unit_price', 'line_total']


class OrderCreateItemSerializer(serializers.Serializer):
    menu_item = serializers.PrimaryKeyRelatedField(queryset=MenuItem.objects.all())
    quantity = serializers.IntegerField(min_value=1, max_value=100)


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    line_items = OrderCreateItemSerializer(many=True, write_only=True)
    table_number = serializers.CharField(source='table.table_number', read_only=True, default=None)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    order_type_display = serializers.CharField(source='get_order_type_display', read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            'id',
            'order_number',
            'order_type',
            'order_type_display',
            'table',
            'table_number',
            'customer_name',
            'customer_phone',
            'status',
            'status_display',
            'notes',
            'subtotal',
            'tax_amount',
            'total_amount',
            'inventory_deducted',
            'created_by',
            'created_by_name',
            'items',
            'line_items',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'order_number',
            'subtotal',
            'tax_amount',
            'total_amount',
            'inventory_deducted',
            'created_by',
            'created_at',
            'updated_at',
        ]

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return 'System'
        return obj.created_by.get_full_name() or obj.created_by.username

    def validate(self, attrs):
        order_type = attrs.get('order_type', 'dine_in')
        table = attrs.get('table')
        line_items = attrs.get('line_items', [])

        if not line_items:
            raise serializers.ValidationError({'line_items': 'An order must contain at least one menu item.'})

        if order_type == 'dine_in':
            if not table:
                raise serializers.ValidationError({'table': 'Please select a table for dine-in orders.'})
            if table.status == 'maintenance':
                raise serializers.ValidationError({'table': f'Table {table.table_number} is under maintenance.'})
        else:
            attrs['table'] = None

        unavailable = [
            entry['menu_item'].name
            for entry in line_items
            if not entry['menu_item'].is_available
        ]
        if unavailable:
            raise serializers.ValidationError({
                'line_items': f'Unavailable items cannot be ordered: {", ".join(unavailable)}.'
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        line_items = validated_data.pop('line_items')
        validated_data.pop('status', None)  # New orders always start as pending
        request = self.context.get('request')
        user = request.user if request and request.user.is_authenticated else None

        # Aggregate quantities if the same menu item appears twice in payload
        merged = {}
        for entry in line_items:
            mi = entry['menu_item']
            if mi.id in merged:
                merged[mi.id] = (mi, merged[mi.id][1] + entry['quantity'])
            else:
                merged[mi.id] = (mi, entry['quantity'])
        item_pairs = list(merged.values())

        deduct_inventory_for_items(item_pairs)

        order = Order.objects.create(
            **validated_data,
            status='pending',
            inventory_deducted=True,
            created_by=user,
        )

        for mi, qty in item_pairs:
            OrderItem.objects.create(
                order=order,
                menu_item=mi,
                quantity=qty,
                unit_price=mi.price,
                line_total=(mi.price * Decimal(qty)).quantize(Decimal('0.01')),
            )

        order.recalculate_totals(save=True)
        sync_table_status_for_order(order)
        return order


class OrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.STATUS_CHOICES)

    def validate_status(self, value):
        order = self.instance
        if order.status in ('completed', 'cancelled') and value != order.status:
            raise serializers.ValidationError(
                f'Order {order.order_number} is already {order.get_status_display()} and cannot be changed.'
            )
        return value

    @transaction.atomic
    def save(self, **kwargs):
        order = self.instance
        new_status = self.validated_data['status']
        if new_status == order.status:
            return order

        order.status = new_status
        order.save(update_fields=['status', 'updated_at'])

        if new_status == 'cancelled':
            restore_inventory_for_order(order)

        sync_table_status_for_order(order)
        return order


class ReservationSerializer(serializers.ModelSerializer):
    table_number = serializers.CharField(source='table.table_number', read_only=True)
    table_capacity = serializers.IntegerField(source='table.capacity', read_only=True)
    table_location = serializers.CharField(source='table.get_location_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Reservation
        fields = [
            'id',
            'customer_name',
            'customer_phone',
            'customer_email',
            'table',
            'table_number',
            'table_capacity',
            'table_location',
            'party_size',
            'reservation_date',
            'reservation_time',
            'duration_minutes',
            'status',
            'status_display',
            'special_requests',
            'created_by',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def validate(self, attrs):
        table = attrs.get('table', getattr(self.instance, 'table', None))
        party_size = attrs.get('party_size', getattr(self.instance, 'party_size', None))
        res_date = attrs.get('reservation_date', getattr(self.instance, 'reservation_date', None))
        res_time = attrs.get('reservation_time', getattr(self.instance, 'reservation_time', None))
        duration = attrs.get('duration_minutes', getattr(self.instance, 'duration_minutes', 90))
        status_val = attrs.get('status', getattr(self.instance, 'status', 'confirmed'))

        if not self.instance and res_date and res_date < timezone.localdate():
            raise serializers.ValidationError({'reservation_date': 'Reservation date cannot be in the past.'})

        if table and party_size and party_size > table.capacity:
            raise serializers.ValidationError({
                'party_size': f'Party size ({party_size}) exceeds Table {table.table_number} capacity ({table.capacity}).'
            })

        if table and table.status == 'maintenance' and status_val in ('confirmed', 'seated'):
            raise serializers.ValidationError({
                'table': f'Table {table.table_number} is currently under maintenance.'
            })

        if table and res_date and res_time and status_val in ('confirmed', 'seated'):
            new_start = datetime.combine(res_date, res_time)
            new_end = new_start + timedelta(minutes=duration or 90)
            qs = Reservation.objects.filter(
                table=table,
                reservation_date=res_date,
                status__in=['confirmed', 'seated'],
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)

            for existing in qs:
                ex_start = datetime.combine(existing.reservation_date, existing.reservation_time)
                ex_end = ex_start + timedelta(minutes=existing.duration_minutes)
                if new_start < ex_end and ex_start < new_end:
                    raise serializers.ValidationError({
                        'reservation_time': (
                            f'Conflicting reservation on {table.table_number}: '
                            f'{existing.customer_name} booked {ex_start.strftime("%H:%M")} - {ex_end.strftime("%H:%M")}.'
                        )
                    })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        reservation = super().create(validated_data)
        if (
            reservation.reservation_date == timezone.localdate()
            and reservation.status == 'confirmed'
            and reservation.table.status == 'available'
        ):
            reservation.table.status = 'reserved'
            reservation.table.save(update_fields=['status'])
        return reservation
