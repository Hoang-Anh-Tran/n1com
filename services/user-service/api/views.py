"""User Service — Views (Auth + User Management)."""
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate, get_user_model

from .serializers import RegisterSerializer, UserSerializer, LoginSerializer
from .permissions import IsAdmin

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """POST /auth/register — Đăng ký user mới."""
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'status': 'success',
            'message': 'User registered successfully',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """POST /auth/login — Đăng nhập, trả về JWT token."""
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(
        username=serializer.validated_data['username'],
        password=serializer.validated_data['password'],
    )
    if user is None:
        return Response(
            {'error': 'Invalid username or password'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    refresh = RefreshToken.for_user(user)
    return Response({
        'status': 'success',
        'user': UserSerializer(user).data,
        'tokens': {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }
    })

@api_view(['POST'])
@permission_classes([AllowAny])
def update_stats(request):
    """POST /auth/update-stats/ — Cập nhật total_spent và order_count (Internal API)."""
    user_id = request.data.get('user_id')
    amount = request.data.get('amount', 0)
    try:
        user = User.objects.get(id=user_id)
        user.total_spent += float(amount)
        user.order_count += 1
        
        # Cập nhật phân khúc khách hàng
        if user.total_spent > 10000000:
            user.segment = 'VIP'
        elif user.total_spent > 5000000:
            user.segment = 'Thân thiết'
        elif user.total_spent > 1000000:
            user.segment = 'Tiềm năng'
            
        user.save()
        return Response({'status': 'success'})
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=404)


class UserListView(generics.ListAPIView):
    """GET /users/ — Danh sách users (Admin only)."""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]


class UserDetailView(generics.RetrieveUpdateAPIView):
    """GET/PUT /users/<id>/ — Chi tiết user."""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    """GET /users/me/ — Thông tin user hiện tại."""
    return Response(UserSerializer(request.user).data)
