from django.db import models

class Product(models.Model):
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100, unique=True)
    price = models.CharField(max_length=50, blank=True, null=True)
    old_price = models.CharField(max_length=50, blank=True, null=True)
    stock_status = models.CharField(max_length=50, blank=True, null=True)
    sizes = models.JSONField(blank=True, null=True)
    attributes = models.JSONField(blank=True, null=True)
    images = models.JSONField(blank=True, null=True)
    url = models.URLField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
