"""Cart Service — Views."""
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Cart, CartItem
from .serializers import CartSerializer, AddToCartSerializer


@api_view(['POST'])
def add_to_cart(request):
    """POST /cart/add — Thêm sản phẩm vào giỏ hàng."""
    serializer = AddToCartSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    cart, _ = Cart.objects.get_or_create(user_id=data['user_id'])

    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product_id=data['product_id'],
        defaults={
            'product_name': data['product_name'],
            'product_price': data['product_price'],
            'quantity': data['quantity'],
        }
    )
    if not created:
        item.quantity += data['quantity']
        item.save()

    return Response({
        'status': 'success',
        'cart': CartSerializer(cart).data
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
def get_cart(request):
    """GET /cart/?user_id=X — Xem giỏ hàng."""
    user_id = request.query_params.get('user_id')
    if not user_id:
        return Response({'error': 'user_id is required'}, status=400)

    try:
        cart = Cart.objects.prefetch_related('items').get(user_id=user_id)
        return Response(CartSerializer(cart).data)
    except Cart.DoesNotExist:
        return Response({'user_id': int(user_id), 'items': [], 'total': 0})


@api_view(['PUT'])
def update_cart_item(request):
    """PUT /cart/update — Cập nhật số lượng."""
    user_id = request.data.get('user_id')
    product_id = request.data.get('product_id')
    quantity = request.data.get('quantity', 1)

    try:
        cart = Cart.objects.get(user_id=user_id)
        item = CartItem.objects.get(cart=cart, product_id=product_id)
        if quantity <= 0:
            item.delete()
        else:
            item.quantity = quantity
            item.save()
        return Response({'status': 'success', 'cart': CartSerializer(cart).data})
    except (Cart.DoesNotExist, CartItem.DoesNotExist):
        return Response({'error': 'Item not found'}, status=404)


@api_view(['DELETE'])
def remove_from_cart(request):
    """DELETE /cart/remove — Xóa item khỏi giỏ hàng."""
    user_id = request.data.get('user_id')
    product_id = request.data.get('product_id')

    try:
        cart = Cart.objects.get(user_id=user_id)
        CartItem.objects.get(cart=cart, product_id=product_id).delete()
        return Response({'status': 'success', 'cart': CartSerializer(cart).data})
    except (Cart.DoesNotExist, CartItem.DoesNotExist):
        return Response({'error': 'Item not found'}, status=404)
