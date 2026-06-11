"""Shipping Service — Views."""
from datetime import date, timedelta
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Shipment
from .serializers import ShipmentSerializer, CreateShipmentSerializer


@api_view(['POST'])
def create_shipment(request):
    """POST /shipping/create — Tạo shipment cho order."""
    serializer = CreateShipmentSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data

    # Check if shipment already exists
    existing = Shipment.objects.filter(order_id=data['order_id']).first()
    if existing:
        return Response({
            'status': 'exists',
            'shipment': ShipmentSerializer(existing).data,
        })

    shipment = Shipment.objects.create(
        order_id=data['order_id'],
        address=data['address'],
        status='processing',
        estimated_delivery=date.today() + timedelta(days=3),
    )

    return Response({
        'status': 'success',
        'shipment': ShipmentSerializer(shipment).data,
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def shipment_status(request):
    """GET /shipping/status?order_id=X — Kiểm tra trạng thái giao hàng."""
    order_id = request.query_params.get('order_id')
    if not order_id:
        return Response({'error': 'order_id is required'}, status=400)

    try:
        shipment = Shipment.objects.get(order_id=order_id)
        return Response(ShipmentSerializer(shipment).data)
    except Shipment.DoesNotExist:
        return Response({'error': 'Shipment not found'}, status=404)


@api_view(['PUT'])
def update_shipment(request, shipment_id):
    """PUT /shipping/<id>/update — Cập nhật trạng thái giao hàng."""
    try:
        shipment = Shipment.objects.get(id=shipment_id)
        new_status = request.data.get('status')
        if new_status:
            shipment.status = new_status
            shipment.save()
        return Response(ShipmentSerializer(shipment).data)
    except Shipment.DoesNotExist:
        return Response({'error': 'Shipment not found'}, status=404)
