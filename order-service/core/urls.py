from django.urls import path
from .views import OrderListCreateAPIView, OrderDetailAPIView, OrderStatsAPIView

urlpatterns = [
    path("orders/", OrderListCreateAPIView.as_view()),
    path("orders/stats/", OrderStatsAPIView.as_view()),
    path("orders/<int:pk>/", OrderDetailAPIView.as_view()),
]
