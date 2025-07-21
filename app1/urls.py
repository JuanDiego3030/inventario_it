from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('proyectos/', views.proyectos, name='proyectos'),
    path('servicios/enlaces/', views.enlaces, name='enlaces'),
    path('servicios/landing-basica/', views.landing_basica, name='landing_basica'),
    path('servicios/landing-profesional/', views.landing_profesional, name='landing_profesional'),
    path('servicios/proyectos-personalizados/', views.proyectos_personalizados, name='proyectos_personalizados'),
    path('servicios/mantenimiento/', views.mantenimiento, name='mantenimiento'),
    path('servicios/seo/', views.seo, name='seo'),
]