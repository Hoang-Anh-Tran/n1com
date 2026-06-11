"""
Order Service — Views.
Workflow: Tạo order → gọi payment-service → gọi shipping-service.
"""
import requests
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Order, OrderItem
from .serializers import OrderSerializer, CreateOrderSerializer


@api_view(['POST'])
def create_order(request):
    """POST /orders/ — Tạo đơn hàng từ cart."""
    serializer = CreateOrderSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    total_price = sum(
        item.get('price', 0) * item.get('quantity', 1)
        for item in data['items']
    )

    # 1. Tạo Order
    order = Order.objects.create(
        user_id=data['user_id'],
        total_price=total_price,
        shipping_address=data['shipping_address'],
        status='pending',
    )

    # 2. Tạo OrderItems
    for item in data['items']:
        OrderItem.objects.create(
            order=order,
            product_id=item.get('product_id'),
            product_name=item.get('product_name', ''),
            price=item.get('price', 0),
            quantity=item.get('quantity', 1),
        )

    # 3. Gọi payment-service (best effort)
    try:
        payment_url = f"{settings.PAYMENT_SERVICE_URL}/payment/pay"
        requests.post(payment_url, json={
            'order_id': order.id,
            'amount': total_price,
            'method': 'cod',
        }, timeout=5)
    except Exception as e:
        print(f"[Order] Payment service call failed: {e}")

    # 4. Cập nhật thông tin user-service (total_spent, order_count)
    try:
        user_service_url = f"{settings.USER_SERVICE_URL}/auth/update-stats/"
        requests.post(user_service_url, json={
            'user_id': data['user_id'],
            'amount': total_price,
        }, timeout=5)
    except Exception as e:
        print(f"[Order] User service update stats failed: {e}")

    return Response({
        'status': 'success',
        'order': OrderSerializer(order).data,
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def list_orders(request):
    """GET /orders/?user_id=X — Danh sách đơn hàng."""
    user_id = request.query_params.get('user_id')
    qs = Order.objects.prefetch_related('items')
    if user_id:
        qs = qs.filter(user_id=user_id)
    return Response({
        'orders': OrderSerializer(qs[:50], many=True).data
    })


@api_view(['GET'])
def order_detail(request, order_id):
    """GET /orders/<id>/ — Chi tiết đơn hàng."""
    try:
        order = Order.objects.prefetch_related('items').get(id=order_id)
        return Response(OrderSerializer(order).data)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)


@api_view(['PUT'])
def update_order_status(request, order_id):
    """PUT /orders/<id>/status — Cập nhật trạng thái (Staff/Admin)."""
    try:
        order = Order.objects.get(id=order_id)
        new_status = request.data.get('status')
        if new_status:
            order.status = new_status
            order.save()

            # Nếu đã thanh toán → gọi shipping-service
            if new_status == 'paid':
                try:
                    shipping_url = f"{settings.SHIPPING_SERVICE_URL}/shipping/create"
                    requests.post(shipping_url, json={
                        'order_id': order.id,
                        'address': order.shipping_address,
                    }, timeout=5)
                except Exception as e:
                    print(f"[Order] Shipping service call failed: {e}")

        return Response(OrderSerializer(order).data)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)
