import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "proyecto.settings")
django.setup()

from app1.models import DocumentacionRed
for n in DocumentacionRed.objects.all():
    print(n.id, n.nombre, n.pos_x, n.pos_y)
