from datetime import datetime, timedelta
from decimal import Decimal
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Category(models.Model):
    """Menu category grouping dishes for display and filtering."""

    ICON_CHOICES = [
        ('utensils', 'Utensils'),
        ('salad', 'Starters & Salads'),
        ('flame', 'Mains & Grill'),
        ('pasta', 'Pasta & Bowls'),
        ('cake', 'Desserts'),
        ('cup', 'Beverages'),
        ('sparkles', 'Chef Specials'),
    ]

    name = models.CharField(max_length=80, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=40, choices=ICON_CHOICES, default='utensils')
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class InventoryItem(models.Model):
    """Ingredient or supply tracked in the restaurant pantry."""

    CATEGORY_CHOICES = [
        ('produce', 'Fresh Produce'),
        ('meat_seafood', 'Meat & Seafood'),
        ('dairy', 'Dairy & Eggs'),
        ('dry_goods', 'Dry Goods & Grains'),
        ('spices', 'Spices & Oils'),
        ('beverages', 'Beverages'),
    ]

    UNIT_CHOICES = [
        ('kg', 'kg'),
        ('g', 'g'),
        ('L', 'L'),
        ('ml', 'ml'),
        ('pcs', 'pcs'),
        ('bottles', 'bottles'),
    ]

    name = models.CharField(max_length=120, unique=True)
    sku = models.CharField(max_length=40, unique=True)
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, default='produce')
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default='kg')
    reorder_level = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    cost_per_unit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=Decimal('0.00')),
                name='inventory_quantity_non_negative',
            ),
            models.CheckConstraint(
                condition=Q(reorder_level__gte=Decimal('0.00')),
                name='inventory_reorder_non_negative',
            ),
            models.CheckConstraint(
                condition=Q(cost_per_unit__gte=Decimal('0.00')),
                name='inventory_cost_non_negative',
            ),
        ]

    @property
    def is_low_stock(self):
        return self.quantity <= self.reorder_level

    @property
    def stock_status(self):
        if self.quantity <= Decimal('0.00'):
            return 'out_of_stock'
        if self.quantity <= self.reorder_level:
            return 'low'
        return 'adequate'

    def __str__(self):
        return f'{self.name} ({self.quantity} {self.unit})'


class MenuItem(models.Model):
    """Dish or beverage available for customer orders."""

    ILLUSTRATION_CHOICES = [
        ('plate', 'Signature Plate'),
        ('salad', 'Artisan Salad'),
        ('soup', 'Warm Soup'),
        ('pasta', 'Pasta Bowl'),
        ('steak', 'Grilled Entree'),
        ('seafood', 'Seafood Dish'),
        ('pizza', 'Wood-Fired Flatbread'),
        ('dessert', 'Pastry & Dessert'),
        ('drink', 'Craft Beverage'),
    ]

    name = models.CharField(max_length=120)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='menu_items',
    )
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    is_available = models.BooleanField(default=True)
    illustration = models.CharField(
        max_length=40,
        choices=ILLUSTRATION_CHOICES,
        default='plate',
    )
    prep_time_minutes = models.PositiveIntegerField(
        default=15,
        validators=[MinValueValidator(1), MaxValueValidator(180)],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category__display_order', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'category'],
                name='unique_menuitem_per_category',
            ),
            models.CheckConstraint(
                condition=Q(price__gt=Decimal('0.00')),
                name='menuitem_price_positive',
            ),
        ]

    def __str__(self):
        return f'{self.name} (${self.price})'


class MenuItemIngredient(models.Model):
    """Recipe mapping defining inventory consumption per ordered menu item."""

    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.CASCADE,
        related_name='ingredients',
    )
    inventory_item = models.ForeignKey(
        InventoryItem,
        on_delete=models.PROTECT,
        related_name='menu_usages',
    )
    quantity_required = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['menu_item', 'inventory_item'],
                name='unique_ingredient_per_menuitem',
            ),
            models.CheckConstraint(
                condition=Q(quantity_required__gt=Decimal('0.00')),
                name='recipe_quantity_positive',
            ),
        ]

    def __str__(self):
        return f'{self.menu_item.name}: {self.quantity_required} {self.inventory_item.unit} {self.inventory_item.name}'


class RestaurantTable(models.Model):
    """Physical dining table tracked for seating and reservations."""

    LOCATION_CHOICES = [
        ('indoor', 'Main Dining'),
        ('patio', 'Garden Patio'),
        ('vip', 'VIP Lounge'),
        ('bar', 'Chef Counter'),
    ]

    STATUS_CHOICES = [
        ('available', 'Available'),
        ('occupied', 'Occupied'),
        ('reserved', 'Reserved'),
        ('maintenance', 'Maintenance'),
    ]

    table_number = models.CharField(max_length=20, unique=True)
    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(24)],
    )
    location = models.CharField(max_length=30, choices=LOCATION_CHOICES, default='indoor')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['table_number']
        constraints = [
            models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name='table_capacity_positive',
            ),
        ]

    def __str__(self):
        return f'{self.table_number} ({self.capacity} seats)'


class Order(models.Model):
    """Customer order with automatic totals and inventory synchronization."""

    ORDER_TYPE_CHOICES = [
        ('dine_in', 'Dine-In'),
        ('takeaway', 'Takeaway'),
        ('delivery', 'Delivery'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    TAX_RATE = Decimal('0.05')

    order_number = models.CharField(max_length=32, unique=True, editable=False)
    order_type = models.CharField(max_length=20, choices=ORDER_TYPE_CHOICES, default='dine_in')
    table = models.ForeignKey(
        RestaurantTable,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    customer_name = models.CharField(max_length=120, default='Walk-in Guest')
    customer_phone = models.CharField(max_length=30, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    inventory_deducted = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_number:
            stamp = timezone.localtime().strftime('%Y%m%d')
            suffix = uuid.uuid4().hex[:6].upper()
            self.order_number = f'ORD-{stamp}-{suffix}'
        super().save(*args, **kwargs)

    def recalculate_totals(self, save=True):
        subtotal = sum(
            (item.line_total for item in self.items.all()),
            Decimal('0.00'),
        )
        tax_amount = (subtotal * self.TAX_RATE).quantize(Decimal('0.01'))
        total_amount = subtotal + tax_amount
        self.subtotal = subtotal
        self.tax_amount = tax_amount
        self.total_amount = total_amount
        if save:
            self.save(update_fields=['subtotal', 'tax_amount', 'total_amount', 'updated_at'])

    def __str__(self):
        return f'{self.order_number} - {self.customer_name} (${self.total_amount})'


class OrderItem(models.Model):
    """Individual line item inside an order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.PROTECT,
        related_name='order_items',
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    line_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name='orderitem_quantity_positive',
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.menu_item.price
        self.line_total = (Decimal(self.quantity) * self.unit_price).quantize(Decimal('0.01'))
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.quantity}x {self.menu_item.name}'


class Reservation(models.Model):
    """Table reservation with overlap and capacity conflict validation."""

    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('seated', 'Seated'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=30)
    customer_email = models.EmailField(blank=True)
    table = models.ForeignKey(
        RestaurantTable,
        on_delete=models.PROTECT,
        related_name='reservations',
    )
    party_size = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    reservation_date = models.DateField()
    reservation_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(
        default=90,
        validators=[MinValueValidator(30), MaxValueValidator(360)],
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')
    special_requests = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservations_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['reservation_date', 'reservation_time']
        constraints = [
            models.CheckConstraint(
                condition=Q(party_size__gte=1),
                name='reservation_party_size_positive',
            ),
        ]

    def clean(self):
        if self.table_id and self.party_size:
            if self.party_size > self.table.capacity:
                raise ValidationError(
                    f'Party size ({self.party_size}) exceeds {self.table.table_number} capacity ({self.table.capacity}).'
                )

        if self.table_id and self.table.status == 'maintenance' and self.status in ('confirmed', 'seated'):
            raise ValidationError(
                f'Table {self.table.table_number} is currently under maintenance.'
            )

        if self.table_id and self.reservation_date and self.reservation_time and self.status in ('confirmed', 'seated'):
            new_start = datetime.combine(self.reservation_date, self.reservation_time)
            new_end = new_start + timedelta(minutes=self.duration_minutes or 90)
            candidates = Reservation.objects.filter(
                table_id=self.table_id,
                reservation_date=self.reservation_date,
                status__in=['confirmed', 'seated'],
            )
            if self.pk:
                candidates = candidates.exclude(pk=self.pk)

            for existing in candidates:
                ex_start = datetime.combine(existing.reservation_date, existing.reservation_time)
                ex_end = ex_start + timedelta(minutes=existing.duration_minutes)
                if new_start < ex_end and ex_start < new_end:
                    raise ValidationError(
                        f'Table {self.table.table_number} already has a reservation from '
                        f'{ex_start.strftime("%H:%M")} to {ex_end.strftime("%H:%M")}.'
                    )

    def __str__(self):
        return f'{self.customer_name} ({self.table.table_number}) on {self.reservation_date} {self.reservation_time}'
