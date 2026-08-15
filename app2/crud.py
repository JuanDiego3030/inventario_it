from app1.models import Proyecto, ProyectoImagen, CategoriaProyecto, Tecnologia
from datetime import datetime

def crear_proyecto(nombre, descripcion, categoria_id, cliente, fecha, caracteristicas, tecnologias, imagenes, tecnologias_nuevas=None):
    categoria = CategoriaProyecto.objects.get(id=categoria_id)
    fecha_obj = None
    if fecha:
        try:
            fecha_obj = datetime.strptime(fecha, "%Y-%m-%d").date()
        except Exception:
            fecha_obj = None
    proyecto = Proyecto.objects.create(
        nombre=nombre,
        descripcion=descripcion,
        categoria=categoria,
        cliente=cliente,
        fecha=fecha_obj,
        caracteristicas=caracteristicas
    )
    # Tecnologías existentes
    tech_ids = list(tecnologias) if tecnologias else []
    # Tecnologías nuevas (por nombre)
    if tecnologias_nuevas:
        for tech_nombre in tecnologias_nuevas:
            tech_obj, _ = Tecnologia.objects.get_or_create(nombre=tech_nombre)
            tech_ids.append(tech_obj.id)
    if tech_ids:
        proyecto.tecnologias.set(tech_ids)
    for img in imagenes:
        ProyectoImagen.objects.create(proyecto=proyecto, imagen=img)
    return proyecto

def actualizar_proyecto(proyecto_id, nombre=None, descripcion=None, categoria_id=None, cliente=None, fecha=None, caracteristicas=None, tecnologias=None, imagenes=None, tecnologias_nuevas=None):
    proyecto = Proyecto.objects.get(id=proyecto_id)
    if nombre is not None:
        proyecto.nombre = nombre
    if descripcion is not None:
        proyecto.descripcion = descripcion
    if categoria_id is not None:
        proyecto.categoria = CategoriaProyecto.objects.get(id=categoria_id)
    if cliente is not None:
        proyecto.cliente = cliente
    if fecha is not None:
        try:
            proyecto.fecha = datetime.strptime(fecha, "%Y-%m-%d").date()
        except Exception:
            pass
    if caracteristicas is not None:
        proyecto.caracteristicas = caracteristicas
    proyecto.save()
    tech_ids = list(tecnologias) if tecnologias else []
    if tecnologias_nuevas:
        for tech_nombre in tecnologias_nuevas:
            tech_obj, _ = Tecnologia.objects.get_or_create(nombre=tech_nombre)
            tech_ids.append(tech_obj.id)
    if tech_ids:
        proyecto.tecnologias.set(tech_ids)
    if imagenes:
        for img in imagenes:
            ProyectoImagen.objects.create(proyecto=proyecto, imagen=img)
    return proyecto

def obtener_proyectos():
    proyectos = Proyecto.objects.select_related('categoria').prefetch_related('imagenes', 'tecnologias').all()
    return proyectos

def eliminar_proyecto(proyecto_id):
    Proyecto.objects.filter(id=proyecto_id).delete()