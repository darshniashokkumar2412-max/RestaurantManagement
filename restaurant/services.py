from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import InventoryItem, Order


def deduct_inventory_for_items(item_quantities):
    """
    Atomically verify and deduct inventory for a list of (menu_item, quantity) pairs.
    Raises ValidationError if any ingredient has insufficient stock.
    """
    required_by_inv_id = defaultdict(Decimal)
    for menu_item, qty in item_quantities:
        for recipe in menu_item.ingredients.select_related('inventory_item').all():
            required_by_inv_id[recipe.inventory_item_id] += recipe.quantity_required * Decimal(qty)

    if not required_by_inv_id:
        return

    with transaction.atomic():
        locked_items = {
            item.id: item
            for item in InventoryItem.objects.select_for_update().filter(id__in=required_by_inv_id.keys())
        }
        shortages = []
        for inv_id, needed in required_by_inv_id.items():
            inv_item = locked_items[inv_id]
            if inv_item.quantity < needed:
                shortages.append(
                    f'{inv_item.name}: need {needed:.2f} {inv_item.unit}, '
                    f'only {inv_item.quantity:.2f} {inv_item.unit} in stock'
                )
        if shortages:
            raise ValidationError({'inventory': shortages})

        for inv_id, needed in required_by_inv_id.items():
            inv_item = locked_items[inv_id]
            inv_item.quantity = (inv_item.quantity - needed).quantize(Decimal('0.01'))
            inv_item.save(update_fields=['quantity', 'last_updated'])


def restore_inventory_for_order(order):
    """
    Atomically restore deducted inventory when an active order is cancelled.
    """
    if not order.inventory_deducted:
        return

    restore_by_inv_id = defaultdict(Decimal)
    for order_item in order.items.select_related('menu_item').all():
        for recipe in order_item.menu_item.ingredients.all():
            restore_by_inv_id[recipe.inventory_item_id] += (
                recipe.quantity_required * Decimal(order_item.quantity)
            )

    with transaction.atomic():
        if restore_by_inv_id:
            locked_items = InventoryItem.objects.select_for_update().filter(
                id__in=restore_by_inv_id.keys()
            )
            for inv_item in locked_items:
                inv_item.quantity = (
                    inv_item.quantity + restore_by_inv_id[inv_item.id]
                ).quantize(Decimal('0.01'))
                inv_item.save(update_fields=['quantity', 'last_updated'])

        order.inventory_deducted = False
        order.save(update_fields=['inventory_deducted', 'updated_at'])


def sync_table_status_for_order(order):
    """Keep dining table availability synchronized with dine-in order lifecycle."""
    table = order.table
    if not table or order.order_type != 'dine_in':
        return

    if order.status in ('pending', 'preparing', 'ready'):
        if table.status != 'occupied':
            table.status = 'occupied'
            table.save(update_fields=['status'])
    elif order.status in ('completed', 'cancelled'):
        has_other_active = Order.objects.filter(
            table=table,
            order_type='dine_in',
            status__in=['pending', 'preparing', 'ready'],
        ).exclude(pk=order.pk).exists()
        if not has_other_active and table.status == 'occupied':
            table.status = 'available'
            table.save(update_fields=['status'])
