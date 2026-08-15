from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from .models import User_admin
from app1.models import CategoriaProyecto, Proyecto, Tecnologia, Servicio


def login_admin(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        password = request.POST.get('password', '')

        try:
            user = User_admin.objects.get(nombre=nombre)
            if user.bloqueado:
                messages.error(request, 'Usuario bloqueado')
            elif user.password == password or check_password(password, user.password):
                request.session['user_admin_id'] = user.id
                return redirect('panel_usuarios')
            else:
                messages.error(request, 'Contraseña incorrecta')
            return render(request, 'login_admin.html')
        except User_admin.DoesNotExist:
            messages.error(request, 'Usuario no encontrado')
            return render(request, 'login_admin.html')

    return render(request, 'login_admin.html')




def panel_usuarios(request):
    user_id = request.session.get('user_admin_id')
    if not user_id:
        messages.error(request, 'Debe iniciar sesión primero')
        return redirect('login_admin')
    user_admin = User_admin.objects.get(id=user_id)

    from app1.models import User
    from django.contrib.auth.hashers import make_password

    if request.method == 'POST':
        if request.POST.get('nuevo_usuario'):
            nombre = request.POST.get('nombre', '').strip()
            email = request.POST.get('email', '').strip()
            telefono = request.POST.get('telefono', '').strip()
            password = request.POST.get('password', '')
            
            if User.objects.filter(nombre=nombre).exists() or User.objects.filter(email=email).exists():
                messages.error(request, 'El nombre de usuario o email ya están en uso.')
            else:
                User.objects.create(
                    nombre=nombre,
                    email=email,
                    telefono=telefono,
                    password=make_password(password)
                )
                messages.success(request, 'Usuario cliente creado correctamente.')

        elif request.POST.get('editar_usuario_id'):
            user_id_edit = request.POST.get('editar_usuario_id')
            user_edit = User.objects.get(id=user_id_edit)
            
            nombre = request.POST.get('nombre', '').strip()
            email = request.POST.get('email', '').strip()
            telefono = request.POST.get('telefono', '').strip()
            password = request.POST.get('password', '')
            bloqueado = request.POST.get('bloqueado') == 'on'

            # Validar si el nombre/email ya existen y no son del mismo usuario
            if User.objects.filter(nombre=nombre).exclude(id=user_id_edit).exists():
                messages.error(request, 'El nombre de usuario ya está en uso.')
            elif User.objects.filter(email=email).exclude(id=user_id_edit).exists():
                messages.error(request, 'El email ya está en uso.')
            else:
                user_edit.nombre = nombre
                user_edit.email = email
                user_edit.telefono = telefono
                user_edit.bloqueado = bloqueado
                if password:
                    user_edit.password = make_password(password)
                user_edit.save()
                messages.success(request, 'Usuario cliente actualizado correctamente.')

        elif request.POST.get('eliminar_usuario_id'):
            User.objects.filter(id=request.POST.get('eliminar_usuario_id')).delete()
            messages.success(request, 'Usuario cliente eliminado correctamente.')

    usuarios = User.objects.all().order_by('-fecha_registro')
    return render(request, 'panel_usuarios.html', {'usuarios': usuarios, 'user': user_admin})