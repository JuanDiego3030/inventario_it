import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "proyecto.settings")
django.setup()

from django.template.loader import render_to_string
from app1.models import DocumentacionRed, Empresa, EnlaceRed, User
from django.test import RequestFactory

req = RequestFactory().get('/inventario/redes/')
req.user = User.objects.filter(email_empresa__isnull=False).first()

nodos = DocumentacionRed.objects.filter(user__email_empresa=req.user.email_empresa)
enlaces = EnlaceRed.objects.filter(user__email_empresa=req.user.email_empresa)

html = render_to_string('netdocs.html', {'nodos': nodos, 'enlaces': enlaces}, request=req)
print("Rendering successful, parsing generated script block:")

import re
match = re.search(r'const rawNodes = \[(.*?)\];', html, re.DOTALL)
if match:
    print(match.group(1))
else:
    print("Could not find rawNodes!")
