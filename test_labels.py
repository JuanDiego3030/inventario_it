import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "proyecto.settings")
django.setup()
from app1.models import DocumentacionRed, User
user = User.objects.filter(email_empresa__isnull=False).first()
nodos = DocumentacionRed.objects.filter(user__email_empresa=user.email_empresa)
for n in nodos:
    print(f"id: {n.id}, label: {n.nombre}, pos_x: {n.pos_x}")
