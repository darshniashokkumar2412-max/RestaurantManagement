from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from restaurant.models import (
    Category,
    InventoryItem,
    MenuItem,
    MenuItemIngredient,
    Order,
    OrderItem,
    Reservation,
    RestaurantTable,
)


class Command(BaseCommand):
    help = 'Seed Saffron & Slate with realistic users, menu, inventory, tables, orders, and reservations.'

    @transaction.atomic
    def handle(self, *args, **options):
        admin_group, _ = Group.objects.get_or_create(name='Admin')
        staff_group, _ = Group.objects.get_or_create(name='Staff')

        admin_user, created_admin = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@saffronandslate.local',
                'first_name': 'Elena',
                'last_name': 'Vance',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created_admin:
            admin_user.set_password('Admin@123')
            admin_user.save()
        admin_user.groups.add(admin_group)

        staff_user, created_staff = User.objects.get_or_create(
            username='staff',
            defaults={
                'email': 'staff@saffronandslate.local',
                'first_name': 'Marcus',
                'last_name': 'Cole',
                'is_staff': True,
                'is_superuser': False,
            },
        )
        if created_staff:
            staff_user.set_password('Staff@123')
            staff_user.save()
        staff_user.groups.add(staff_group)

        if Category.objects.exists():
            self.stdout.write(self.style.WARNING('Database already seeded. Users ensured.'))
            return

        categories_data = [
            ('Starters & Salads', 'Crisp seasonal greens, artisanal burrata, and small plates', 'salad', 1),
            ('Mains & Grill', 'Wood-fired steaks, roasted poultry, and fresh catch', 'flame', 2),
            ('Pasta & Bowls', 'Handmade pasta and warm saffron-infused grain bowls', 'pasta', 3),
            ('Wood-Fired Flatbreads', 'Sourdough flatbreads baked to order', 'sparkles', 4),
            ('Desserts', 'House-made pastries and decadent finales', 'cake', 5),
            ('Craft Beverages', 'Artisan sodas, espresso, and zero-proof botanicals', 'cup', 6),
        ]
        categories = {}
        for name, desc, icon, order_idx in categories_data:
            categories[name] = Category.objects.create(
                name=name,
                description=desc,
                icon=icon,
                display_order=order_idx,
            )

        inventory_data = [
            ('Heirloom Tomatoes', 'INV-PRO-001', 'produce', '18.00', 'kg', '5.00', '4.20'),
            ('Baby Spinach & Greens', 'INV-PRO-002', 'produce', '4.50', 'kg', '5.00', '6.50'),
            ('Wild Mushrooms', 'INV-PRO-003', 'produce', '9.00', 'kg', '3.00', '11.00'),
            ('Fresh Basil', 'INV-PRO-004', 'produce', '2.00', 'kg', '1.00', '9.00'),
            ('Ribeye Beef Cuts', 'INV-MEA-001', 'meat_seafood', '24.00', 'pcs', '6.00', '14.50'),
            ('Atlantic Salmon Fillets', 'INV-MEA-002', 'meat_seafood', '5.00', 'pcs', '6.00', '10.80'),
            ('Free-Range Chicken Breast', 'INV-MEA-003', 'meat_seafood', '18.00', 'pcs', '5.00', '5.40'),
            ('Burrata Cheese', 'INV-DAI-001', 'dairy', '16.00', 'pcs', '5.00', '4.10'),
            ('Parmigiano Reggiano', 'INV-DAI-002', 'dairy', '7.50', 'kg', '2.50', '22.00'),
            ('Cultured Butter', 'INV-DAI-003', 'dairy', '10.00', 'kg', '3.00', '8.20'),
            ('Artisan Pasta Dough', 'INV-DRY-001', 'dry_goods', '20.00', 'kg', '4.00', '3.80'),
            ('Sourdough Dough Balls', 'INV-DRY-002', 'dry_goods', '28.00', 'pcs', '8.00', '1.50'),
            ('Saffron Threads', 'INV-SPI-001', 'spices', '45.00', 'g', '15.00', '5.20'),
            ('Extra Virgin Olive Oil', 'INV-SPI-002', 'spices', '14.00', 'L', '4.00', '12.50'),
            ('Dark Chocolate 70%', 'INV-DRY-003', 'dry_goods', '6.00', 'kg', '2.00', '15.00'),
            ('Sparkling Mineral Water', 'INV-BEV-001', 'beverages', '42.00', 'bottles', '12.00', '1.40'),
            ('Botanical Citrus Syrup', 'INV-BEV-002', 'beverages', '3.50', 'L', '4.00', '7.80'),
            ('Specialty Espresso Beans', 'INV-BEV-003', 'beverages', '8.00', 'kg', '2.50', '19.00'),
        ]
        inv = {}
        for name, sku, cat, qty, unit, reorder, cost in inventory_data:
            inv[name] = InventoryItem.objects.create(
                name=name,
                sku=sku,
                category=cat,
                quantity=Decimal(qty),
                unit=unit,
                reorder_level=Decimal(reorder),
                cost_per_unit=Decimal(cost),
            )

        menu_specs = [
            (
                'Heirloom Burrata Salad', 'Starters & Salads',
                'Creamy pugliese burrata, heirloom tomatoes, basil oil, and aged balsamic.',
                '16.50', 'salad', 10, True,
                [('Heirloom Tomatoes', '0.25'), ('Burrata Cheese', '1.00'), ('Fresh Basil', '0.03'), ('Extra Virgin Olive Oil', '0.03')],
            ),
            (
                'Truffle Wild Mushroom Soup', 'Starters & Salads',
                'Velvety forest mushroom bisque finished with cultured butter and herb crostini.',
                '13.00', 'soup', 12, True,
                [('Wild Mushrooms', '0.25'), ('Cultured Butter', '0.05')],
            ),
            (
                'Charred Baby Greens Bowl', 'Starters & Salads',
                'Baby spinach, roasted shallots, shaved parmigiano, and lemon vinaigrette.',
                '14.00', 'salad', 8, True,
                [('Baby Spinach & Greens', '0.20'), ('Parmigiano Reggiano', '0.04'), ('Extra Virgin Olive Oil', '0.02')],
            ),
            (
                'Prime Ribeye Steak', 'Mains & Grill',
                '12oz seared prime ribeye, rosemary jus, and roasted garlic butter.',
                '38.00', 'steak', 22, True,
                [('Ribeye Beef Cuts', '1.00'), ('Cultured Butter', '0.06'), ('Wild Mushrooms', '0.15')],
            ),
            (
                'Saffron Pan-Seared Salmon', 'Mains & Grill',
                'Crispy skin Atlantic salmon with saffron beurre blanc and wilted spinach.',
                '31.00', 'seafood', 18, True,
                [('Atlantic Salmon Fillets', '1.00'), ('Saffron Threads', '0.20'), ('Baby Spinach & Greens', '0.15'), ('Cultured Butter', '0.05')],
            ),
            (
                'Herb Roasted Free-Range Chicken', 'Mains & Grill',
                'Half-roasted pasture chicken with pan jus and blistered heirloom tomatoes.',
                '26.00', 'plate', 24, True,
                [('Free-Range Chicken Breast', '1.00'), ('Heirloom Tomatoes', '0.20'), ('Extra Virgin Olive Oil', '0.03')],
            ),
            (
                'Saffron Tagliatelle Alfredo', 'Pasta & Bowls',
                'House-extruded ribbon pasta tossed in saffron cream and aged parmigiano.',
                '24.50', 'pasta', 16, True,
                [('Artisan Pasta Dough', '0.25'), ('Saffron Threads', '0.15'), ('Parmigiano Reggiano', '0.08'), ('Cultured Butter', '0.05')],
            ),
            (
                'Wild Mushroom Risotto Pasta', 'Pasta & Bowls',
                'Slow-simmered roasted mushrooms, garlic oil, and fresh basil.',
                '23.00', 'pasta', 17, True,
                [('Artisan Pasta Dough', '0.25'), ('Wild Mushrooms', '0.22'), ('Parmigiano Reggiano', '0.06')],
            ),
            (
                'Margherita Sourdough Flatbread', 'Wood-Fired Flatbreads',
                'Blistered 48-hour sourdough crust, crushed heirloom tomatoes, burrata, and basil.',
                '19.00', 'pizza', 14, True,
                [('Sourdough Dough Balls', '1.00'), ('Heirloom Tomatoes', '0.20'), ('Burrata Cheese', '1.00'), ('Fresh Basil', '0.03')],
            ),
            (
                'Valrhona Dark Chocolate Tart', 'Desserts',
                'Silky 70% dark chocolate ganache tart with sea salt flake.',
                '12.50', 'dessert', 8, True,
                [('Dark Chocolate 70%', '0.15'), ('Cultured Butter', '0.05')],
            ),
            (
                'Sparkling Yuzu Citrus Spritz', 'Craft Beverages',
                'House botanical citrus cordial topped with chilled sparkling mineral water.',
                '8.50', 'drink', 4, True,
                [('Sparkling Mineral Water', '1.00'), ('Botanical Citrus Syrup', '0.08')],
            ),
            (
                'Single-Origin Double Espresso', 'Craft Beverages',
                'Rich double ristretto pulled fresh to order.',
                '5.50', 'drink', 4, True,
                [('Specialty Espresso Beans', '0.03')],
            ),
        ]

        menu_items = {}
        for name, cat_name, desc, price, illus, prep, avail, recipe in menu_specs:
            mi = MenuItem.objects.create(
                name=name,
                category=categories[cat_name],
                description=desc,
                price=Decimal(price),
                illustration=illus,
                prep_time_minutes=prep,
                is_available=avail,
            )
            for ing_name, qty_req in recipe:
                MenuItemIngredient.objects.create(
                    menu_item=mi,
                    inventory_item=inv[ing_name],
                    quantity_required=Decimal(qty_req),
                )
            menu_items[name] = mi

        table_specs = [
            ('T-01', 2, 'indoor', 'available', 'Window bistro two-top'),
            ('T-02', 2, 'indoor', 'occupied', 'Near open kitchen'),
            ('T-03', 4, 'indoor', 'available', 'Center dining booth'),
            ('T-04', 4, 'indoor', 'reserved', 'Corner booth'),
            ('T-05', 6, 'indoor', 'available', 'Family banquet table'),
            ('P-01', 2, 'patio', 'available', 'Lantern patio corner'),
            ('P-02', 4, 'patio', 'occupied', 'Heated garden terrace'),
            ('VIP-1', 8, 'vip', 'available', 'Private slate dining alcove'),
            ('BAR-1', 2, 'bar', 'available', 'Chef pass counter seats'),
        ]
        tables = {}
        for tnum, cap, loc, status, notes in table_specs:
            tables[tnum] = RestaurantTable.objects.create(
                table_number=tnum,
                capacity=cap,
                location=loc,
                status=status,
                notes=notes,
            )

        now = timezone.now()
        historical_orders = [
            (6, 'completed', 'dine_in', 'T-01', 'Olivia Martin', [
                ('Heirloom Burrata Salad', 2),
                ('Prime Ribeye Steak', 2),
                ('Sparkling Yuzu Citrus Spritz', 2),
            ]),
            (5, 'completed', 'takeaway', None, 'Daniel Park', [
                ('Margherita Sourdough Flatbread', 2),
                ('Valrhona Dark Chocolate Tart', 1),
            ]),
            (4, 'completed', 'dine_in', 'T-03', 'Sophia Chen', [
                ('Saffron Tagliatelle Alfredo', 2),
                ('Saffron Pan-Seared Salmon', 1),
                ('Single-Origin Double Espresso', 2),
            ]),
            (3, 'completed', 'delivery', None, 'Liam Patel', [
                ('Herb Roasted Free-Range Chicken', 2),
                ('Truffle Wild Mushroom Soup', 2),
            ]),
            (2, 'completed', 'dine_in', 'VIP-1', 'Ava & Co.', [
                ('Prime Ribeye Steak', 3),
                ('Heirloom Burrata Salad', 3),
                ('Valrhona Dark Chocolate Tart', 3),
                ('Sparkling Yuzu Citrus Spritz', 4),
            ]),
            (1, 'completed', 'dine_in', 'T-05', 'Noah Brooks', [
                ('Wild Mushroom Risotto Pasta', 2),
                ('Margherita Sourdough Flatbread', 1),
                ('Single-Origin Double Espresso', 2),
            ]),
            (0, 'completed', 'takeaway', None, 'Grace Kim', [
                ('Charred Baby Greens Bowl', 1),
                ('Saffron Tagliatelle Alfredo', 1),
            ]),
            (0, 'preparing', 'dine_in', 'T-02', 'Ethan Wright', [
                ('Prime Ribeye Steak', 1),
                ('Saffron Pan-Seared Salmon', 1),
                ('Sparkling Yuzu Citrus Spritz', 2),
            ]),
            (0, 'pending', 'dine_in', 'P-02', 'Maya Alvarez', [
                ('Heirloom Burrata Salad', 1),
                ('Margherita Sourdough Flatbread', 1),
                ('Valrhona Dark Chocolate Tart', 2),
            ]),
        ]

        for days_ago, status, otype, tnum, cname, lines in historical_orders:
            order = Order.objects.create(
                order_type=otype,
                table=tables[tnum] if tnum else None,
                customer_name=cname,
                customer_phone='555-0142',
                status=status,
                inventory_deducted=True,
                created_by=staff_user,
            )
            for item_name, qty in lines:
                mi = menu_items[item_name]
                OrderItem.objects.create(
                    order=order,
                    menu_item=mi,
                    quantity=qty,
                    unit_price=mi.price,
                    line_total=mi.price * qty,
                )
            order.recalculate_totals(save=True)
            target_dt = now - timedelta(days=days_ago, hours=(days_ago % 4) + 1)
            Order.objects.filter(pk=order.pk).update(created_at=target_dt, updated_at=target_dt)

        today = timezone.localdate()
        reservations_data = [
            ('Clara Bennett', '555-234-8910', 'clara@example.com', 'T-04', 4, today, time(19, 30), 90, 'confirmed', 'Anniversary dessert requested'),
            ('Julian Vance', '555-876-5432', 'julian@example.com', 'VIP-1', 6, today + timedelta(days=1), time(20, 0), 120, 'confirmed', 'Quiet corner seating'),
            ('Nadia Kapoor', '555-345-6789', 'nadia@example.com', 'P-01', 2, today + timedelta(days=1), time(18, 30), 90, 'confirmed', 'Gluten-free menu inquiry'),
            ('Lucas Meyer', '555-998-1122', 'lucas@example.com', 'T-03', 3, today + timedelta(days=2), time(19, 0), 90, 'confirmed', ''),
        ]
        for cname, phone, email, tnum, psize, rdate, rtime, dur, status, req in reservations_data:
            Reservation.objects.create(
                customer_name=cname,
                customer_phone=phone,
                customer_email=email,
                table=tables[tnum],
                party_size=psize,
                reservation_date=rdate,
                reservation_time=rtime,
                duration_minutes=dur,
                status=status,
                special_requests=req,
                created_by=admin_user,
            )

        self.stdout.write(self.style.SUCCESS('Successfully seeded Saffron & Slate database.'))
