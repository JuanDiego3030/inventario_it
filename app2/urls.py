from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login, name='login'),
    path('panel-proyectos/', views.panel_proyectos, name='panel_proyectos'),
    path('panel-servicios/', views.panel_servicios, name='panel_servicios'),
]