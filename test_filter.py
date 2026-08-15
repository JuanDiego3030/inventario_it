import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'proyecto.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.sessions.middleware import SessionMiddleware
from app1.models import Equipo, Empresa, User
from app1.views import apply_empresa_filter

factory = RequestFactory()
request = factory.get('/')
middleware = SessionMiddleware(lambda r: None)
middleware.process_request(request)
request.session.save()

# Create a dummy user and empresa if they don't exist
user, _ = User.objects.get_or_create(email='test@test.com', defaults={'email_empresa': 'test@test.com', 'nombre': 'Test'})
empresa1, _ = Empresa.objects.get_or_create(nombre='Empresa Test 1', user=user)
empresa2, _ = Empresa.objects.get_or_create(nombre='Empresa Test 2', user=user)

# Create equipos
Equipo.objects.get_or_create(nombre='Eq 1', user=user, empresa=empresa1)
Equipo.objects.get_or_create(nombre='Eq 2', user=user, empresa=empresa2)
Equipo.objects.get_or_create(nombre='Eq Unassigned', user=user)

qs = Equipo.objects.all()

# No filter
print("Total equipos:", apply_empresa_filter(request, qs).count())

# Set active empresa
request.session['empresa_activa_id'] = empresa1.id
print("Equipos for Empresa 1:", apply_empresa_filter(request, qs).count())

request.session['empresa_activa_id'] = empresa2.id
print("Equipos for Empresa 2:", apply_empresa_filter(request, qs).count())

