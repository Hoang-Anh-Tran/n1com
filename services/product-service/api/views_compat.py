"""
Product Service — Compatibility Views.
Cung cấp API paths tương thích với frontend cũ (FastAPI format).
"""
import json
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Category, Product, Review
from .serializers import ProductSerializer, ProductCreateSerializer


@api_view(['GET'])
def legacy_list_products(request):
    """GET /api/products/?limit=200 — Compatible with old FastAPI format."""
    limit = int(request.query_params.get('limit', 200))
    category = request.query_params.get('category')
    
    qs = Product.objects.select_related('category').all()
    if category:
        qs = qs.filter(category__name=category)
    
    products = []
    for p in qs[:limit]:
        # Map to category key format (e.g. "Điện tử" → "dien_tu")
        cat_key = _category_to_key(p.category.name) if p.category else ''
        products.append({
            'product_id': f'PRD-{p.id:04d}',
            'name': p.name,
            'category': cat_key,
            'price': p.price,
            'description': p.description,
            'rating': p.rating,
            'review_count': p.review_count,
            'stock': p.stock,
            'tags': p.tags or [],
            'icon': '',
            'created_at': str(p.created_at) if p.created_at else '',
        })
    
    return Response({'products': products, 'total': len(products)})


@api_view(['POST'])
def legacy_create_product(request):
    """POST /api/products/ — Compatible with old FastAPI format."""
    data = request.data
    category_key = data.get('category', 'dien_tu')
    category_name = _key_to_category(category_key)
    
    cat, _ = Category.objects.get_or_create(
        name=category_name,
        defaults={'icon': '📦', 'color': '#6366f1'}
    )
    
    product = Product.objects.create(
        name=data.get('name', ''),
        price=data.get('price', 0),
        stock=data.get('stock', 100),
        description=data.get('description', ''),
        category=cat,
        rating=data.get('rating', 5.0),
        review_count=data.get('review_count', 0),
        tags=data.get('tags', []),
    )
    
    return Response({
        'status': 'success',
        'product_id': f'PRD-{product.id:04d}',
        'message': 'Product created successfully',
    }, status=status.HTTP_201_CREATED)


@api_view(['PUT'])
def legacy_update_product(request, product_id):
    """PUT /api/products/<product_id> — Compatible with old format."""
    # product_id format: PRD-0001 or numeric
    try:
        if product_id.startswith('PRD-'):
            pid = int(product_id.replace('PRD-', ''))
        else:
            pid = int(product_id)
        product = Product.objects.get(id=pid)
    except (Product.DoesNotExist, ValueError):
        return Response({'detail': 'Product not found'}, status=404)
    
    data = request.data
    if 'name' in data:
        product.name = data['name']
    if 'price' in data:
        product.price = data['price']
    if 'description' in data:
        product.description = data['description']
    if 'stock' in data:
        product.stock = data['stock']
    product.save()
    
    return Response({'status': 'success', 'message': 'Product updated'})


@api_view(['DELETE'])
def legacy_delete_product(request, product_id):
    """DELETE /api/products/<product_id> — Compatible with old format."""
    try:
        if product_id.startswith('PRD-'):
            pid = int(product_id.replace('PRD-', ''))
        else:
            pid = int(product_id)
        product = Product.objects.get(id=pid)
        product.delete()
        return Response({'status': 'success', 'message': 'Product deleted'})
    except (Product.DoesNotExist, ValueError):
        return Response({'detail': 'Product not found'}, status=404)


@api_view(['POST'])
def legacy_checkout(request):
    """POST /api/products/checkout — Forward to order-service."""
    import requests
    data = request.data

    # Resolve user_id from customer_id (CUST-0501 → 501) or direct user_id
    user_id = _resolve_user_id(data.get('customer_id'), data.get('user_id'))

    # Build order for order-service
    order_data = {
        'user_id': user_id,
        'shipping_address': data.get('shipping_address', 'Đặt qua frontend'),
        'items': [
            {
                'product_id': item.get('product_id', ''),
                'product_name': item.get('name', ''),
                'price': item.get('price', 0),
                'quantity': item.get('quantity', 1),
            }
            for item in data.get('items', [])
        ]
    }

    try:
        resp = requests.post('http://localhost:8003/orders/create', json=order_data, timeout=5)
        result = resp.json()
        order_id = result.get('order', {}).get('id', 'N/A')

        # Forward payment method if provided
        payment_method = data.get('payment_method', 'cod')
        try:
            requests.post('http://localhost:8004/payment/pay', json={
                'order_id': order_id,
                'amount': data.get('total_amount', 0),
                'method': payment_method,
            }, timeout=5)
        except Exception:
            pass

        # Update user stats (total_spent, order_count, segment)
        if user_id:
            try:
                requests.post('http://localhost:8000/auth/update-stats/', json={
                    'user_id': user_id,
                    'amount': data.get('total_amount', 0),
                }, timeout=5)
            except Exception:
                pass

        return Response({
            'status': 'success',
            'order_id': order_id,
            'message': 'Order created',
        })
    except Exception as e:
        # Fallback — just acknowledge
        return Response({
            'status': 'success',
            'order_id': f'ORD-{__import__("uuid").uuid4().hex[:6].upper()}',
            'message': 'Order placed (offline mode)',
        })


def _resolve_user_id(customer_id=None, user_id=None):
    """Resolve user_id from customer_id (CUST-0501 → 501) or direct user_id."""
    if customer_id and isinstance(customer_id, str) and customer_id.startswith('CUST-'):
        try:
            return int(customer_id.replace('CUST-', ''))
        except ValueError:
            pass
    if user_id:
        try:
            return int(user_id)
        except (ValueError, TypeError):
            pass
    return 0


# ─── Category key mapping ───
CATEGORY_MAP = {
    'dien_tu': 'Điện tử',
    'thoi_trang': 'Thời trang',
    'lam_dep': 'Làm đẹp',
    'thuc_pham': 'Thực phẩm',
    'sach': 'Sách',
    'the_thao': 'Thể thao',
    'nha_cua': 'Nhà cửa',
    'y_te': 'Y tế',
    'o_to': 'Ô tô',
    'do_choi': 'Đồ chơi',
}
REVERSE_MAP = {v: k for k, v in CATEGORY_MAP.items()}


def _category_to_key(name):
    return REVERSE_MAP.get(name, name.lower().replace(' ', '_'))


def _key_to_category(key):
    return CATEGORY_MAP.get(key, key)
