import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "proyecto.settings")
django.setup()
from app1.models import DocumentacionRed
for n in DocumentacionRed.objects.all():
    print(f"id: {n.id}, pos_x: {n.pos_x}, pos_y: {n.pos_y}")
