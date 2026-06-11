"""Product Service — Serializers."""
from rest_framework import serializers
from .models import Category, Product, Book, Electronics, Fashion


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        exclude = ['product']


class ElectronicsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Electronics
        exclude = ['product']


class FashionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fashion
        exclude = ['product']


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    book_detail = BookSerializer(read_only=True)
    electronics_detail = ElectronicsSerializer(read_only=True)
    fashion_detail = FashionSerializer(read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'price', 'stock', 'description', 'category',
                  'category_name', 'rating', 'review_count', 'tags',
                  'book_detail', 'electronics_detail', 'fashion_detail',
                  'created_at', 'updated_at']


class ProductCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['name', 'price', 'stock', 'description', 'category',
                  'rating', 'review_count', 'tags']
