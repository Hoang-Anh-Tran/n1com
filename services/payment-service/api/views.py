"""Payment Service — Views."""
import uuid
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Payment
from .serializers import PaymentSerializer, PaymentRequestSerializer


@api_view(['POST'])
def pay(request):
    """POST /payment/pay — Xử lý thanh toán."""
    serializer = PaymentRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data

    # Check if payment already exists for this order
    existing = Payment.objects.filter(order_id=data['order_id']).first()
    if existing:
        return Response({
            'status': 'exists',
            'payment': PaymentSerializer(existing).data,
        })

    # Simulate payment processing
    payment = Payment.objects.create(
        order_id=data['order_id'],
        amount=data['amount'],
        method=data.get('method', 'cod'),
        status='success',  # Simulated: always success for demo
        transaction_id=f"TXN-{uuid.uuid4().hex[:10].upper()}",
    )

    return Response({
        'status': 'success',
        'payment': PaymentSerializer(payment).data,
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def payment_status(request):
    """GET /payment/status?order_id=X — Kiểm tra trạng thái thanh toán."""
    order_id = request.query_params.get('order_id')
    if not order_id:
        return Response({'error': 'order_id is required'}, status=400)

    try:
        payment = Payment.objects.get(order_id=order_id)
        return Response(PaymentSerializer(payment).data)
    except Payment.DoesNotExist:
        return Response({'error': 'Payment not found'}, status=404)
