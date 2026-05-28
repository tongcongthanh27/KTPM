from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Count, Sum, F
from .models import Product, Category
from .serializers import ProductSerializer, CategorySerializer


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductListCreateAPIView(APIView):
    def get(self, request):
        queryset = Product.objects.all().order_by("-id")
        # Optional filtering by type
        product_type = request.query_params.get('type')
        category_id = request.query_params.get('category_id')
        if product_type:
            queryset = queryset.filter(product_type=product_type)
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        return Response(ProductSerializer(queryset, many=True).data)

    def post(self, request):
        serializer = ProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ProductDetailAPIView(APIView):
    def get_object(self, pk):
        return Product.objects.filter(pk=pk).first()

    def get(self, request, pk):
        product = self.get_object(pk)
        if not product:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ProductSerializer(product).data)

    def put(self, request, pk):
        product = self.get_object(pk)
        if not product:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = ProductSerializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        product = self.get_object(pk)
        if not product:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        product.delete()
        return Response({"detail": "Product deleted."})


class ProductValidateAPIView(APIView):
    def get(self, request, pk):
        product = Product.objects.filter(pk=pk).first()
        if not product:
            return Response({"valid": False, "reason": "not_found"}, status=status.HTTP_404_NOT_FOUND)
        return Response({
            "valid": True, 
            "product_id": product.id, 
            "product_type": product.product_type,
            "stock": product.stock, 
            "price": str(product.price)
        })


class ProductStatsAPIView(APIView):
    def get(self, request):
        total_products = Product.objects.count()
        total_categories = Category.objects.count()
        out_of_stock = Product.objects.filter(stock__lte=0).count()
        
        products_by_type = list(Product.objects.values('product_type').annotate(count=Count('id')))
        products_by_category = list(Product.objects.exclude(category__isnull=True).values(category_name=F('category__name')).annotate(count=Count('id')))
        
        top_selling = list(Product.objects.order_by('-quantity_sold')[:5].values(
            'id', 'name', 'price', 'quantity_sold', 'stock', 'image_thumbnail_url'
        ))

        return Response({
            "total_products": total_products,
            "total_categories": total_categories,
            "out_of_stock": out_of_stock,
            "by_type": products_by_type,
            "by_category": products_by_category,
            "top_selling": top_selling
        })
