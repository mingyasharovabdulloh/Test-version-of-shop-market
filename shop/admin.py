from django.contrib import admin
from .models import (
    Category,
    Product,
    ProductImage,
    ProductFeature,
    ProductSpecification,
    ProductReview,
    Order
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductFeatureInline(admin.TabularInline):
    model = ProductFeature
    extra = 1


class ProductSpecificationInline(admin.TabularInline):
    model = ProductSpecification
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "price",
        "stock",
        "is_active",
        "is_featured",
    )

    list_filter = (
        "category",
        "is_active",
        "is_featured",
    )

    search_fields = ("name", "description")

    prepopulated_fields = {"slug": ("name",)}

    list_editable = (
        "price",
        "stock",
        "is_active",
    )

    inlines = [
        ProductImageInline,
        ProductFeatureInline,
        ProductSpecificationInline,
    ]


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "user",
        "rating",
        "created_at",
    )

    list_filter = ("rating", "created_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id", "full_name", "amount",
        "provider", "status", "created_at"
    )
    list_filter = ("provider", "status")
    readonly_fields = (
        "amount", "items", "provider",
        "status", "created_at"
    )