from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.signing import Signer, BadSignature
from django.contrib.auth.hashers import check_password
from .models import Manager, AdminUser
from .serializers import ManagerSerializer, AdminLoginSerializer


class AdminLoginAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = AdminLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']

        try:
            admin = AdminUser.objects.get(username=username)
        except AdminUser.DoesNotExist:
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        
        if not admin.is_active:
            return Response({"error": "Account is inactive"}, status=status.HTTP_401_UNAUTHORIZED)
            
        if not check_password(password, admin.password_hash):
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)
            
        signer = Signer()
        token = signer.sign(str(admin.id))
        
        return Response({
            "token": token,
            "username": admin.username
        }, status=status.HTTP_200_OK)


class AdminVerifyTokenAPIView(APIView):
    def post(self, request):
        token = request.data.get("token")
        if not token:
            return Response({"error": "No token provided"}, status=status.HTTP_400_BAD_REQUEST)
            
        signer = Signer()
        try:
            admin_id = signer.unsign(token)
            admin = AdminUser.objects.get(id=admin_id, is_active=True)
            return Response({
                "valid": True,
                "admin_id": admin.id,
                "username": admin.username
            })
        except (BadSignature, AdminUser.DoesNotExist):
            return Response({"error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)


class ManagerListCreateAPIView(APIView):
    def get(self, request):
        return Response(ManagerSerializer(Manager.objects.all(), many=True).data)

    def post(self, request):
        serializer = ManagerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
