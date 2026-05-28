from django.db import models


class Manager(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    level = models.CharField(max_length=30, default="L1")
    created_at = models.DateTimeField(auto_now_add=True)


class AdminUser(models.Model):
    username = models.CharField(max_length=150, unique=True)
    password_hash = models.CharField(max_length=128)
    email = models.EmailField(unique=True, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username
