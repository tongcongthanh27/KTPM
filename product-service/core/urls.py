from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProductDetailAPIView, 
    ProductListCreateAPIView, 
    ProductValidateAPIView,
    ProductStatsAPIView,
    CategoryViewSet
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet)

urlpatterns = [
    # New Generic Routes
    path("", include(router.urls)),
    path("products/", ProductListCreateAPIView.as_view(), name="product-list"),
    path("products/stats/", ProductStatsAPIView.as_view(), name="product-stats"),
    path("products/<int:pk>/", ProductDetailAPIView.as_view(), name="product-detail"),
    path("products/<int:pk>/validate/", ProductValidateAPIView.as_view(), name="product-validate"),
    
    # Aliases for backward compatibility
    path("books/", ProductListCreateAPIView.as_view()),
    path("books/<int:pk>/", ProductDetailAPIView.as_view()),
    path("books/<int:pk>/validate/", ProductValidateAPIView.as_view()),
]
