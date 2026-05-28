from django.db import migrations
from django.contrib.auth.hashers import make_password

def seed_admin(apps, schema_editor):
    AdminUser = apps.get_model('core', 'AdminUser')
    if not AdminUser.objects.filter(username='admin').exists():
        AdminUser.objects.create(
            username='admin',
            password_hash=make_password('123456'),
            is_active=True
        )

class Migration(migrations.Migration):
    dependencies = [
        ('core', '0001_initial'),
    ]
    operations = [
        migrations.RunPython(seed_admin),
    ]
