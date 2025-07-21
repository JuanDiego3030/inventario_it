from django.shortcuts import render
from .models import Proyecto

# Create your views here.
def index(request):
    # Proyectos destacados (puedes filtrar por destacado=True si lo usas)
    proyectos_destacados = Proyecto.objects.prefetch_related('imagenes', 'categoria', 'tecnologias')[:3]
    return render(request, 'index.html', {'proyectos_destacados': proyectos_destacados})

def proyectos(request):
    proyectos = Proyecto.objects.prefetch_related('imagenes', 'categoria', 'tecnologias').all()
    return render(request, 'proyectos.html', {'proyectos': proyectos})

def enlaces(request):
    return render(request, 'servicios/enlaces.html')

def landing_basica(request):
    return render(request, 'servicios/landing-basica.html')

def landing_profesional(request):
    return render(request, 'servicios/landing-profesional.html')

def proyectos_personalizados(request):
    return render(request, 'servicios/proyectos-personalizados.html')

def mantenimiento(request):
    return render(request, 'servicios/mantenimiento.html')

def seo(request):
    return render(request, 'servicios/seo.html')
    return render(request, 'servicios/mantenimiento.html')

def seo(request):
    return render(request, 'servicios/seo.html')
