from django.urls import path
from .views import ManagerListCreateAPIView, AdminLoginAPIView, AdminVerifyTokenAPIView

urlpatterns = [
    path("managers/", ManagerListCreateAPIView.as_view()),
    path("admin/login/", AdminLoginAPIView.as_view()),
    path("admin/verify/", AdminVerifyTokenAPIView.as_view()),
]
