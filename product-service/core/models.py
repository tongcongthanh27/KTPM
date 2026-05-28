from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True, null=True, blank=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"


class Product(models.Model):
    PRODUCT_TYPES = (
        ('book', 'Book'),
        ('phone', 'Smartphone'),
        ('laptop', 'Laptop'),
        ('clothes', 'Clothing'),
        ('food', 'Food & Grocery'),
        ('drink', 'Beverages'),
        ('shoes', 'Footwear'),
        ('components', 'PC Components'),
        ('appliance', 'Home Appliance'),
        ('beauty', 'Beauty & Health'),
    )

    external_id = models.BigIntegerField(unique=True, null=True, blank=True)
    name = models.CharField(max_length=255)
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPES, default='book')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    
    # Common fields
    brand = models.CharField(max_length=120, blank=True, default="")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock = models.IntegerField(default=0)
    
    short_description = models.TextField(blank=True, default="")
    description = models.TextField(blank=True)
    
    # Specific attributes (JSON format for flexibility: e.g., {"ram": "8GB", "author": "..."})
    attributes = models.JSONField(default=dict, blank=True)

    # Analytics
    rating_average = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    review_count = models.IntegerField(default=0)
    quantity_sold = models.IntegerField(default=0)

    # Media
    image_base_url = models.TextField(blank=True, default="")
    image_large_url = models.TextField(blank=True, default="")
    image_medium_url = models.TextField(blank=True, default="")
    image_small_url = models.TextField(blank=True, default="")
    image_thumbnail_url = models.TextField(blank=True, default="")

    # Legacy/Source info
    source_category = models.CharField(max_length=80, blank=True, default="uncategorized")
    source_brand = models.CharField(max_length=80, blank=True, default="unknown")
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'core_book' # Keep the table name for now to avoid breaking existing data immediately
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["product_type"]),
            models.Index(fields=["source_category"]),
        ]

    def __str__(self):
        return f"{self.id} - {self.name}"
