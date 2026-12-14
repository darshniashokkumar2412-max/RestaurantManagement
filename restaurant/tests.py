from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    Category,
    InventoryItem,
    MenuItem,
    MenuItemIngredient,
    Order,
    Reservation,
    RestaurantTable,
)


class RestaurantSystemTests(TestCase):
    def setUp(self):
        self.admin_group, _ = Group.objects.get_or_create(name='Admin')
        self.staff_group, _ = Group.objects.get_or_create(name='Staff')

        self.admin_user = User.objects.create_user(
            username='admin_test',
            password='Password123!',
            is_staff=True,
            is_superuser=True,
        )
        self.admin_user.groups.add(self.admin_group)

        self.staff_user = User.objects.create_user(
            username='staff_test',
            password='Password123!',
            is_staff=True,
        )
        self.staff_user.groups.add(self.staff_group)

        self.category = Category.objects.create(name='Mains', icon='flame', display_order=1)
        self.inv_salmon = InventoryItem.objects.create(
            name='Salmon Fillet',
            sku='SKU-SAL-01',
            category='meat_seafood',
            quantity=Decimal('5.00'),
            unit='pcs',
            reorder_level=Decimal('2.00'),
            cost_per_unit=Decimal('10.00'),
        )
        self.inv_butter = InventoryItem.objects.create(
            name='Butter',
            sku='SKU-BUT-01',
            category='dairy',
            quantity=Decimal('1.50'),
            unit='kg',
            reorder_level=Decimal('2.00'),
            cost_per_unit=Decimal('8.00'),
        )
        self.menu_salmon = MenuItem.objects.create(
            name='Seared Salmon',
            category=self.category,
            price=Decimal('30.00'),
            is_available=True,
        )
        MenuItemIngredient.objects.create(
            menu_item=self.menu_salmon,
            inventory_item=self.inv_salmon,
            quantity_required=Decimal('1.00'),
        )
        MenuItemIngredient.objects.create(
            menu_item=self.menu_salmon,
            inventory_item=self.inv_butter,
            quantity_required=Decimal('0.10'),
        )

        self.table_1 = RestaurantTable.objects.create(
            table_number='T-01',
            capacity=4,
            location='indoor',
            status='available',
        )
        self.table_2 = RestaurantTable.objects.create(
            table_number='T-02',
            capacity=2,
            location='patio',
            status='available',
        )

        self.client = APIClient()

    def test_authentication_required_for_pages_and_api(self):
        resp_page = self.client.get(reverse('dashboard'))
        self.assertEqual(resp_page.status_code, 302)
        self.assertIn('/login/', resp_page.url)

        resp_api = self.client.get('/api/dashboard/')
        self.assertEqual(resp_api.status_code, status.HTTP_403_FORBIDDEN)

    def test_all_authenticated_pages_render(self):
        self.client.force_login(self.staff_user)
        for route in ['dashboard', 'menu', 'orders', 'tables', 'inventory', 'reservations']:
            resp = self.client.get(reverse(route))
            self.assertEqual(resp.status_code, 200, f'Route {route} failed to render')
            self.assertContains(resp, 'Saffron &amp; Slate')

    def test_role_permissions_enforced(self):
        self.client.force_login(self.staff_user)

        # Staff cannot create menu items or adjust inventory or delete reservations
        resp_menu = self.client.post('/api/menu-items/', {
            'name': 'Unauthorized Dish',
            'category': self.category.id,
            'price': '12.00',
        }, format='json')
        self.assertEqual(resp_menu.status_code, status.HTTP_403_FORBIDDEN)

        resp_inv = self.client.post('/api/inventory/', {
            'name': 'Salt',
            'sku': 'SKU-SALT',
            'quantity': '5.00',
            'reorder_level': '1.00',
        }, format='json')
        self.assertEqual(resp_inv.status_code, status.HTTP_403_FORBIDDEN)

        # Staff CAN update table availability
        resp_tbl = self.client.patch(
            f'/api/tables/{self.table_1.id}/availability/',
            {'status': 'reserved'},
            format='json',
        )
        self.assertEqual(resp_tbl.status_code, status.HTTP_200_OK)
        self.table_1.refresh_from_db()
        self.assertEqual(self.table_1.status, 'reserved')

        # Admin CAN create menu items
        self.client.force_login(self.admin_user)
        resp_admin_menu = self.client.post('/api/menu-items/', {
            'name': 'Herb Salad',
            'category': self.category.id,
            'price': '14.50',
            'is_available': True,
        }, format='json')
        self.assertEqual(resp_admin_menu.status_code, status.HTTP_201_CREATED)

    def test_order_lifecycle_totals_inventory_and_table_sync(self):
        self.client.force_login(self.staff_user)

        # Create order for 2x Seared Salmon ($30 each -> $60 subtotal + $3 tax = $63)
        resp = self.client.post('/api/orders/', {
            'order_type': 'dine_in',
            'table': self.table_1.id,
            'customer_name': 'Alice Doe',
            'line_items': [{'menu_item': self.menu_salmon.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        data = resp.json()
        self.assertEqual(Decimal(data['subtotal']), Decimal('60.00'))
        self.assertEqual(Decimal(data['tax_amount']), Decimal('3.00'))
        self.assertEqual(Decimal(data['total_amount']), Decimal('63.00'))

        # Inventory deducted: 5 - 2 = 3 salmon; 1.50 - 0.20 = 1.30 butter
        self.inv_salmon.refresh_from_db()
        self.inv_butter.refresh_from_db()
        self.assertEqual(self.inv_salmon.quantity, Decimal('3.00'))
        self.assertEqual(self.inv_butter.quantity, Decimal('1.30'))

        # Table marked occupied
        self.table_1.refresh_from_db()
        self.assertEqual(self.table_1.status, 'occupied')

        # Attempting to order 4 salmon (only 3 left) should fail cleanly without changing stock
        resp_short = self.client.post('/api/orders/', {
            'order_type': 'takeaway',
            'customer_name': 'Bob',
            'line_items': [{'menu_item': self.menu_salmon.id, 'quantity': 4}],
        }, format='json')
        self.assertEqual(resp_short.status_code, status.HTTP_400_BAD_REQUEST)
        self.inv_salmon.refresh_from_db()
        self.assertEqual(self.inv_salmon.quantity, Decimal('3.00'))

        # Cancelling the first order restores inventory and frees table
        order_id = data['id']
        resp_cancel = self.client.patch(f'/api/orders/{order_id}/', {'status': 'cancelled'}, format='json')
        self.assertEqual(resp_cancel.status_code, status.HTTP_200_OK)
        self.inv_salmon.refresh_from_db()
        self.inv_butter.refresh_from_db()
        self.table_1.refresh_from_db()
        self.assertEqual(self.inv_salmon.quantity, Decimal('5.00'))
        self.assertEqual(self.inv_butter.quantity, Decimal('1.50'))
        self.assertEqual(self.table_1.status, 'available')

        # Cancelled order cannot transition again
        resp_reopen = self.client.patch(f'/api/orders/{order_id}/', {'status': 'preparing'}, format='json')
        self.assertEqual(resp_reopen.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reservation_conflict_and_capacity_validation(self):
        self.client.force_login(self.staff_user)
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()

        # Party size > table_2 capacity (2) rejected
        resp_cap = self.client.post('/api/reservations/', {
            'customer_name': 'Big Party',
            'customer_phone': '555-1111',
            'table': self.table_2.id,
            'party_size': 4,
            'reservation_date': tomorrow,
            'reservation_time': '19:00',
            'duration_minutes': 90,
        }, format='json')
        self.assertEqual(resp_cap.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid reservation 19:00 - 20:30
        resp_ok = self.client.post('/api/reservations/', {
            'customer_name': 'Clara',
            'customer_phone': '555-2222',
            'table': self.table_1.id,
            'party_size': 3,
            'reservation_date': tomorrow,
            'reservation_time': '19:00',
            'duration_minutes': 90,
        }, format='json')
        self.assertEqual(resp_ok.status_code, status.HTTP_201_CREATED)
        res_id = resp_ok.json()['id']

        # Overlapping reservation 19:45 - 21:15 on same table rejected
        resp_conflict = self.client.post('/api/reservations/', {
            'customer_name': 'Overlap Guest',
            'customer_phone': '555-3333',
            'table': self.table_1.id,
            'party_size': 2,
            'reservation_date': tomorrow,
            'reservation_time': '19:45',
            'duration_minutes': 90,
        }, format='json')
        self.assertEqual(resp_conflict.status_code, status.HTTP_400_BAD_REQUEST)

        # Non-overlapping reservation 20:30 - 22:00 succeeds
        resp_adj = self.client.post('/api/reservations/', {
            'customer_name': 'Next Seating',
            'customer_phone': '555-4444',
            'table': self.table_1.id,
            'party_size': 2,
            'reservation_date': tomorrow,
            'reservation_time': '20:30',
            'duration_minutes': 90,
        }, format='json')
        self.assertEqual(resp_adj.status_code, status.HTTP_201_CREATED)

        # Seat and complete workflow
        resp_seat = self.client.post(f'/api/reservations/{res_id}/seat/')
        self.assertEqual(resp_seat.status_code, status.HTTP_200_OK)
        self.table_1.refresh_from_db()
        self.assertEqual(self.table_1.status, 'occupied')

        resp_done = self.client.post(f'/api/reservations/{res_id}/complete/')
        self.assertEqual(resp_done.status_code, status.HTTP_200_OK)
        self.table_1.refresh_from_db()
        self.assertEqual(self.table_1.status, 'available')

    def test_dashboard_stats_reflect_real_database(self):
        self.client.force_login(self.admin_user)
        self.client.post('/api/orders/', {
            'order_type': 'takeaway',
            'customer_name': 'Test Guest',
            'line_items': [{'menu_item': self.menu_salmon.id, 'quantity': 1}],
        }, format='json')

        resp = self.client.get('/api/dashboard/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        payload = resp.json()
        self.assertEqual(payload['metrics']['total_orders'], 1)
        self.assertEqual(payload['metrics']['available_tables'], 2)
        self.assertEqual(payload['metrics']['total_menu_items'], 1)
        self.assertEqual(payload['metrics']['low_stock_count'], 1)  # Butter is 1.40 <= 2.00
        self.assertEqual(len(payload['sales_overview']), 7)
        self.assertAlmostEqual(payload['metrics']['total_revenue'], 31.50, places=2)
