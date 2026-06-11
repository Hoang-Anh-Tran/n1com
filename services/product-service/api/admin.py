"""Product Service — Admin."""
from django.contrib import admin
from .models import Category, Product, Book, Electronics, Fashion


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon', 'color']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'stock', 'category', 'rating', 'created_at']
    list_filter = ['category']
    search_fields = ['name']


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['product', 'author', 'isbn']


@admin.register(Electronics)
class ElectronicsAdmin(admin.ModelAdmin):
    list_display = ['product', 'brand', 'warranty']


@admin.register(Fashion)
class FashionAdmin(admin.ModelAdmin):
    list_display = ['product', 'size', 'color']
