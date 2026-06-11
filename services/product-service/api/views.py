"""Product Service — Views."""
from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Category, Product, Book, Electronics, Fashion
from .serializers import (CategorySerializer, ProductSerializer,
                          ProductCreateSerializer)


class CategoryViewSet(viewsets.ModelViewSet):
    """CRUD cho Category."""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductViewSet(viewsets.ModelViewSet):
    """CRUD cho Product."""
    queryset = Product.objects.select_related(
        'category', 'book_detail', 'electronics_detail', 'fashion_detail'
    ).all()

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return ProductCreateSerializer
        return ProductSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category__name=category)
        return qs
