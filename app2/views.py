from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from .models import User_admin
from .crud import crear_proyecto, obtener_proyectos, eliminar_proyecto
from app1.models import CategoriaProyecto, Proyecto, Tecnologia, Servicio


def login(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        password = request.POST.get('password', '')

        try:
            user = User_admin.objects.get(nombre=nombre)
            if user.bloqueado:
                messages.error(request, 'Usuario bloqueado')
            elif user.password == password or check_password(password, user.password):
                request.session['user_admin_id'] = user.id
                return redirect('panel_proyectos')
            else:
                messages.error(request, 'Contraseña incorrecta')
            return render(request, 'login.html')
        except User_admin.DoesNotExist:
            messages.error(request, 'Usuario no encontrado')
            return render(request, 'login.html')

    return render(request, 'login.html')


def panel_proyectos(request):
    user_id = request.session.get('user_admin_id')
    if not user_id:
        messages.error(request, 'Debe iniciar sesión primero')
        return redirect('login')

    if request.method == 'POST':
        # Crear nueva categoría
        if request.POST.get('nueva_categoria'):
            nombre_categoria = request.POST.get('nombre_categoria', '').strip()
            if nombre_categoria:
                if not CategoriaProyecto.objects.filter(nombre__iexact=nombre_categoria).exists():
                    CategoriaProyecto.objects.create(nombre=nombre_categoria)
                    messages.success(request, 'Categoría creada correctamente')
                else:
                    messages.error(request, 'La categoría ya existe')
            else:
                messages.error(request, 'El nombre de la categoría es obligatorio')
        # Editar proyecto
        elif request.POST.get('editar_id'):
            editar_id = request.POST.get('editar_id')
            nombre = request.POST.get('nombre', '').strip()
            descripcion = request.POST.get('descripcion', '').strip()
            categoria_id = request.POST.get('categoria')
            cliente = request.POST.get('cliente', '').strip()
            fecha = request.POST.get('fecha', '').strip()
            caracteristicas = request.POST.get('caracteristicas', '').strip()
            tecnologias = request.POST.getlist('tecnologias')
            imagenes = request.FILES.getlist('imagenes')
            tecnologias_nuevas = request.POST.getlist('tecnologias_nuevas')
            errores = []
            if not nombre:
                errores.append('El nombre es obligatorio.')
            if not descripcion:
                errores.append('La descripción es obligatoria.')
            if not categoria_id:
                errores.append('La categoría es obligatoria.')
            if errores:
                for error in errores:
                    messages.error(request, error)
            else:
                from .crud import actualizar_proyecto
                actualizar_proyecto(
                    editar_id, nombre, descripcion, categoria_id, cliente, fecha, caracteristicas, tecnologias, imagenes, tecnologias_nuevas
                )
                messages.success(request, 'Proyecto actualizado correctamente')
        # Eliminar proyecto
        elif request.POST.get('eliminar_id'):
            eliminar_proyecto(request.POST.get('eliminar_id'))
            messages.success(request, 'Proyecto eliminado')
        # Crear proyecto
        else:
            nombre = request.POST.get('nombre', '').strip()
            descripcion = request.POST.get('descripcion', '').strip()
            categoria_id = request.POST.get('categoria')
            cliente = request.POST.get('cliente', '').strip()
            fecha = request.POST.get('fecha', '').strip()
            caracteristicas = request.POST.get('caracteristicas', '').strip()
            tecnologias = request.POST.getlist('tecnologias')
            imagenes = request.FILES.getlist('imagenes')
            tecnologias_nuevas = request.POST.getlist('tecnologias_nuevas')
            errores = []
            if not nombre:
                errores.append('El nombre es obligatorio.')
            if not descripcion:
                errores.append('La descripción es obligatoria.')
            if not categoria_id:
                errores.append('La categoría es obligatoria.')
            if errores:
                for error in errores:
                    messages.error(request, error)
            else:
                crear_proyecto(
                    nombre, descripcion, categoria_id, cliente, fecha, caracteristicas, tecnologias, imagenes, tecnologias_nuevas
                )
                messages.success(request, 'Proyecto registrado correctamente')

    proyectos = obtener_proyectos()
    categorias = CategoriaProyecto.objects.all()
    tecnologias = Tecnologia.objects.all()
    return render(request, 'panel_proyectos.html', {
        'proyectos': proyectos,
        'categorias': categorias,
        'tecnologias': tecnologias
    })


def panel_servicios(request):
    user_id = request.session.get('user_admin_id')
    if not user_id:
        messages.error(request, 'Debe iniciar sesión primero')
        return redirect('login')

    if request.method == 'POST':
        if request.POST.get('editar_servicio_id'):
            servicio_id = request.POST.get('editar_servicio_id')
            nombre = request.POST.get('nombre', '').strip()
            descripcion = request.POST.get('descripcion', '').strip()
            precio = request.POST.get('precio', '').strip()
            imagen = request.FILES.get('imagen')
            servicio = Servicio.objects.get(id=servicio_id)
            if nombre:
                servicio.nombre = nombre
            if descripcion:
                servicio.descripcion = descripcion
            if precio:
                servicio.precio = precio
            if imagen:
                servicio.imagen = imagen
            servicio.save()
            messages.success(request, 'Servicio actualizado correctamente')
        elif request.POST.get('eliminar_servicio_id'):
            Servicio.objects.filter(id=request.POST.get('eliminar_servicio_id')).delete()
            messages.success(request, 'Servicio eliminado')
        elif request.POST.get('nuevo_servicio'):
            nombre = request.POST.get('nombre', '').strip()
            descripcion = request.POST.get('descripcion', '').strip()
            precio = request.POST.get('precio', '').strip()
            imagen = request.FILES.get('imagen')
            if nombre and descripcion:
                Servicio.objects.create(nombre=nombre, descripcion=descripcion, precio=precio, imagen=imagen)
                messages.success(request, 'Servicio creado correctamente')
            else:
                messages.error(request, 'Nombre y descripción son obligatorios')

    servicios = Servicio.objects.all()
    return render(request, 'panel_servicios.html', {'servicios': servicios})