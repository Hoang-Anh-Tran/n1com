"""
User Service — Compatibility Views.
Cung cấp API paths tương thích với frontend cũ (FastAPI format).
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.contrib.auth import authenticate, get_user_model

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def legacy_user_login(request):
    """POST /api/user/login — Compatible with old FastAPI format."""
    email = request.data.get('email', '')
    password = request.data.get('password', '')
    
    # Try to find user by email
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({'detail': 'Email không tồn tại'}, status=401)
    
    # Authenticate
    auth_user = authenticate(username=user.username, password=password)
    if auth_user is None:
        return Response({'detail': 'Mật khẩu không đúng'}, status=401)
    
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(auth_user)
    
    return Response({
        'user': {
            'id': auth_user.id,
            'customer_id': f'CUST-{auth_user.id:04d}',
            'name': f'{auth_user.first_name} {auth_user.last_name}'.strip() or auth_user.username,
            'email': auth_user.email,
            'phone': auth_user.phone or '',
            'role': auth_user.role,
            'segment': auth_user.segment,
            'total_spent': auth_user.total_spent,
            'order_count': auth_user.order_count,
        },
        'tokens': {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def legacy_user_register(request):
    """POST /api/user/register — Compatible with old FastAPI format."""
    data = request.data
    name = data.get('name', '')
    email = data.get('email', '')
    phone = data.get('phone', '')
    password = data.get('password', '')
    
    if User.objects.filter(email=email).exists():
        return Response({'detail': 'Email đã được sử dụng'}, status=400)
    
    name_parts = name.split()
    first_name = name_parts[0] if name_parts else ''
    last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''
    
    user = User.objects.create_user(
        username=email.split('@')[0] + str(User.objects.count()),
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role='customer',
    )
    
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(user)
    
    return Response({
        'user': {
            'id': user.id,
            'customer_id': f'CUST-{user.id:04d}',
            'name': name,
            'email': email,
            'phone': phone,
            'role': 'customer',
            'segment': 'Mới',
            'total_spent': 0,
            'order_count': 0,
        },
        'tokens': {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def legacy_staff_login(request):
    """POST /api/staff/login — Compatible with old FastAPI format."""
    email = request.data.get('email', '')
    password = request.data.get('password', '')
    
    # Try to find staff by email
    try:
        user = User.objects.get(email=email, role__in=['staff', 'admin'])
    except User.DoesNotExist:
        return Response({'detail': 'Tài khoản nhân viên không tồn tại'}, status=401)
    
    auth_user = authenticate(username=user.username, password=password)
    if auth_user is None:
        return Response({'detail': 'Mật khẩu không đúng'}, status=401)
    
    return Response({
        'user': {
            'staff_id': f'STAFF-{auth_user.id:04d}',
            'name': f'{auth_user.first_name} {auth_user.last_name}'.strip() or auth_user.username,
            'email': auth_user.email,
            'role': 'staff',
        }
    })
