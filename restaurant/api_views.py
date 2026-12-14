from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Count, F, ProtectedError, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Category,
    InventoryItem,
    MenuItem,
    Order,
    OrderItem,
    Reservation,
    RestaurantTable,
)
from .permissions import IsAdminOnly, IsAdminOrReadOnly, IsAuthenticatedStaffOrAdmin, get_user_role
from .serializers import (
    CategorySerializer,
    InventoryItemSerializer,
    MenuItemSerializer,
    OrderSerializer,
    OrderStatusUpdateSerializer,
    ReservationSerializer,
    RestaurantTableSerializer,
)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {'detail': 'Cannot delete category while menu items belong to it.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MenuItemViewSet(viewsets.ModelViewSet):
    serializer_class = MenuItemSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        qs = MenuItem.objects.select_related('category').prefetch_related(
            'ingredients__inventory_item'
        )
        category = self.request.query_params.get('category')
        available = self.request.query_params.get('available')
        search = self.request.query_params.get('search')

        if category:
            qs = qs.filter(category_id=category)
        if available in ('true', 'false'):
            qs = qs.filter(is_available=(available == 'true'))
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(description__icontains=search)
                | Q(category__name__icontains=search)
            )
        return qs

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {'detail': 'Cannot delete menu item referenced by existing orders. Mark it unavailable instead.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class InventoryItemViewSet(viewsets.ModelViewSet):
    serializer_class = InventoryItemSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        qs = InventoryItem.objects.all()
        category = self.request.query_params.get('category')
        low_stock = self.request.query_params.get('low_stock')
        search = self.request.query_params.get('search')

        if category:
            qs = qs.filter(category=category)
        if low_stock == 'true':
            qs = qs.filter(quantity__lte=F('reorder_level'))
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(sku__icontains=search))
        return qs

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {'detail': 'Cannot delete inventory item linked to menu recipes.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], permission_classes=[IsAdminOnly])
    def adjust_stock(self, request, pk=None):
        item = self.get_object()
        try:
            delta = Decimal(str(request.data.get('delta', '0')))
        except Exception:
            return Response({'detail': 'Invalid quantity adjustment.'}, status=status.HTTP_400_BAD_REQUEST)

        new_qty = (item.quantity + delta).quantize(Decimal('0.01'))
        if new_qty < Decimal('0.00'):
            return Response(
                {'detail': 'Stock quantity cannot drop below zero.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        item.quantity = new_qty
        item.save(update_fields=['quantity', 'last_updated'])
        return Response(self.get_serializer(item).data)


class RestaurantTableViewSet(viewsets.ModelViewSet):
    queryset = RestaurantTable.objects.all()
    serializer_class = RestaurantTableSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'update_availability'):
            return [IsAuthenticatedStaffOrAdmin()]
        return [IsAdminOnly()]

    def get_queryset(self):
        qs = RestaurantTable.objects.all()
        status_filter = self.request.query_params.get('status')
        location = self.request.query_params.get('location')
        if status_filter:
            qs = qs.filter(status=status_filter)
        if location:
            qs = qs.filter(location=location)
        return qs

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {'detail': 'Cannot delete table with existing reservations.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post', 'patch'], url_path='availability')
    def update_availability(self, request, pk=None):
        table = self.get_object()
        new_status = request.data.get('status')
        valid_statuses = {choice[0] for choice in RestaurantTable.STATUS_CHOICES}
        if new_status not in valid_statuses:
            return Response(
                {'detail': f'Invalid status. Choose from: {", ".join(sorted(valid_statuses))}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        table.status = new_status
        table.save(update_fields=['status'])
        return Response(self.get_serializer(table).data)


class OrderViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticatedStaffOrAdmin]
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        qs = Order.objects.select_related('table', 'created_by').prefetch_related('items__menu_item')
        status_filter = self.request.query_params.get('status')
        order_type = self.request.query_params.get('order_type')
        search = self.request.query_params.get('search')

        if status_filter:
            qs = qs.filter(status=status_filter)
        if order_type:
            qs = qs.filter(order_type=order_type)
        if search:
            qs = qs.filter(
                Q(order_number__icontains=search)
                | Q(customer_name__icontains=search)
                | Q(table__table_number__icontains=search)
            )
        return qs

    def get_serializer_class(self):
        if self.action in ('partial_update', 'update_status'):
            return OrderStatusUpdateSerializer
        return OrderSerializer

    def partial_update(self, request, *args, **kwargs):
        order = self.get_object()
        serializer = OrderStatusUpdateSerializer(instance=order, data=request.data)
        serializer.is_valid(raise_exception=True)
        updated_order = serializer.save()
        return Response(OrderSerializer(updated_order, context={'request': request}).data)

    @action(detail=True, methods=['post'], url_path='status')
    def update_status(self, request, pk=None):
        return self.partial_update(request)


class ReservationViewSet(viewsets.ModelViewSet):
    serializer_class = ReservationSerializer

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAdminOnly()]
        return [IsAuthenticatedStaffOrAdmin()]

    def get_queryset(self):
        qs = Reservation.objects.select_related('table', 'created_by')
        res_date = self.request.query_params.get('date')
        status_filter = self.request.query_params.get('status')
        search = self.request.query_params.get('search')

        if res_date:
            qs = qs.filter(reservation_date=res_date)
        if status_filter:
            qs = qs.filter(status=status_filter)
        if search:
            qs = qs.filter(
                Q(customer_name__icontains=search)
                | Q(customer_phone__icontains=search)
                | Q(table__table_number__icontains=search)
            )
        return qs

    def _release_table_if_idle(self, table):
        has_active_order = table.orders.filter(
            order_type='dine_in',
            status__in=['pending', 'preparing', 'ready'],
        ).exists()
        if not has_active_order and table.status in ('reserved', 'occupied'):
            table.status = 'available'
            table.save(update_fields=['status'])

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def seat(self, request, pk=None):
        reservation = self.get_object()
        if reservation.status != 'confirmed':
            return Response(
                {'detail': 'Only confirmed reservations can be marked as seated.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reservation.status = 'seated'
        reservation.save(update_fields=['status', 'updated_at'])
        reservation.table.status = 'occupied'
        reservation.table.save(update_fields=['status'])
        return Response(self.get_serializer(reservation).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def complete(self, request, pk=None):
        reservation = self.get_object()
        if reservation.status not in ('confirmed', 'seated'):
            return Response(
                {'detail': 'Reservation is already finalized.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reservation.status = 'completed'
        reservation.save(update_fields=['status', 'updated_at'])
        self._release_table_if_idle(reservation.table)
        return Response(self.get_serializer(reservation).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def cancel(self, request, pk=None):
        reservation = self.get_object()
        if reservation.status in ('completed', 'cancelled'):
            return Response(
                {'detail': 'Reservation cannot be cancelled in its current state.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reservation.status = 'cancelled'
        reservation.save(update_fields=['status', 'updated_at'])
        self._release_table_if_idle(reservation.table)
        return Response(self.get_serializer(reservation).data)


class CurrentUserAPIView(APIView):
    permission_classes = [IsAuthenticatedStaffOrAdmin]

    def get(self, request):
        user = request.user
        return Response({
            'id': user.id,
            'username': user.username,
            'full_name': user.get_full_name() or user.username,
            'email': user.email,
            'role': get_user_role(user),
            'is_admin': get_user_role(user) == 'admin',
        })


class DashboardStatsAPIView(APIView):
    permission_classes = [IsAuthenticatedStaffOrAdmin]

    def get(self, request):
        today = timezone.localdate()
        valid_orders = Order.objects.exclude(status='cancelled')

        total_orders = Order.objects.count()
        today_orders = Order.objects.filter(created_at__date=today).count()
        active_orders = Order.objects.filter(status__in=['pending', 'preparing', 'ready']).count()

        total_revenue = valid_orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        today_revenue = valid_orders.filter(created_at__date=today).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

        table_counts = RestaurantTable.objects.aggregate(
            total=Count('id'),
            available=Count('id', filter=Q(status='available')),
            occupied=Count('id', filter=Q(status='occupied')),
            reserved=Count('id', filter=Q(status='reserved')),
        )

        total_menu_items = MenuItem.objects.count()
        available_menu_items = MenuItem.objects.filter(is_available=True).count()

        low_stock_qs = InventoryItem.objects.filter(quantity__lte=F('reorder_level')).order_by('quantity')
        out_of_stock_count = InventoryItem.objects.filter(quantity__lte=Decimal('0.00')).count()
        total_inventory = InventoryItem.objects.count()

        low_stock_items = InventoryItemSerializer(low_stock_qs[:8], many=True).data

        recent_orders_qs = Order.objects.select_related('table', 'created_by').prefetch_related('items__menu_item')[:6]
        recent_orders = OrderSerializer(recent_orders_qs, many=True).data

        # 7-day sales overview ending today
        start_date = today - timedelta(days=6)
        daily_rows = (
            valid_orders.filter(created_at__date__gte=start_date)
            .annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(revenue=Sum('total_amount'), orders=Count('id'))
        )
        daily_map = {row['day']: row for row in daily_rows}
        sales_overview = []
        for offset in range(7):
            d = start_date + timedelta(days=offset)
            row = daily_map.get(d)
            sales_overview.append({
                'date': d.isoformat(),
                'label': d.strftime('%a'),
                'revenue': float(row['revenue']) if row and row['revenue'] else 0.0,
                'orders': row['orders'] if row else 0,
            })

        # Category sales breakdown
        cat_rows = (
            OrderItem.objects.exclude(order__status='cancelled')
            .values('menu_item__category__name')
            .annotate(revenue=Sum('line_total'), quantity=Sum('quantity'))
            .order_by('-revenue')
        )
        category_breakdown = [
            {
                'category': row['menu_item__category__name'] or 'Other',
                'revenue': float(row['revenue'] or 0),
                'quantity': row['quantity'] or 0,
            }
            for row in cat_rows
        ]

        # Order status breakdown
        status_rows = Order.objects.values('status').annotate(count=Count('id'))
        order_status_breakdown = {row['status']: row['count'] for row in status_rows}

        upcoming_res_qs = Reservation.objects.select_related('table').filter(
            reservation_date__gte=today,
            status__in=['confirmed', 'seated'],
        ).order_by('reservation_date', 'reservation_time')[:5]
        upcoming_reservations = ReservationSerializer(upcoming_res_qs, many=True).data

        return Response({
            'metrics': {
                'total_orders': total_orders,
                'today_orders': today_orders,
                'active_orders': active_orders,
                'total_revenue': float(total_revenue),
                'today_revenue': float(today_revenue),
                'total_tables': table_counts['total'] or 0,
                'available_tables': table_counts['available'] or 0,
                'occupied_tables': table_counts['occupied'] or 0,
                'reserved_tables': table_counts['reserved'] or 0,
                'total_menu_items': total_menu_items,
                'available_menu_items': available_menu_items,
                'total_inventory_items': total_inventory,
                'low_stock_count': low_stock_qs.count(),
                'out_of_stock_count': out_of_stock_count,
                'today_reservations': Reservation.objects.filter(
                    reservation_date=today,
                    status__in=['confirmed', 'seated'],
                ).count(),
            },
            'low_stock_items': low_stock_items,
            'recent_orders': recent_orders,
            'sales_overview': sales_overview,
            'category_breakdown': category_breakdown,
            'order_status_breakdown': order_status_breakdown,
            'upcoming_reservations': upcoming_reservations,
        })
