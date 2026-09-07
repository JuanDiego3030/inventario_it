import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import check_password, make_password
from django.db.models import Q, Count
from django.http import JsonResponse
from django.utils import timezone
from .models import User
from functools import wraps
from .models import PermisoUsuario, NivelAcceso, ModuloChoices

def requiere_permiso(modulo, nivel_requerido=1):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = _get_user(request)
            if not user:
                messages.error(request, 'Debe iniciar sesión para acceder al panel.')
                return redirect('login')
                
            if user.rol != 'admin':
                try:
                    perm = user.permisos.get(modulo=modulo)
                    if perm.nivel < nivel_requerido:
                        messages.error(request, 'No tienes permiso suficiente para realizar esta acción.')
                        return redirect('dashboard')
                except PermisoUsuario.DoesNotExist:
                    messages.error(request, 'No tienes acceso a esta sección.')
                    return redirect('dashboard')
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator



# ─── Vistas Generales ─────────────────────────────────────────────────────────

def index(request):
    return render(request, 'index.html', {'current_user': None})


def _get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '')


def login_view(request):
    from .models import User, AuditoriaLogin

    if request.session.get('user_id'):
        return redirect('dashboard')

    if request.method == 'POST':
        email_empresa = request.POST.get('email_empresa', '').strip()
        nombre = request.POST.get('nombre', '').strip()
        password = request.POST.get('password', '')
        ip = _get_client_ip(request)

        if not email_empresa or not nombre or not password:
            messages.error(request, 'Ingrese correo de la empresa, nombre de usuario y contraseña.')
            return render(request, 'login.html', {'email_empresa': email_empresa, 'nombre': nombre})

        try:
            user = User.objects.filter(email_empresa__iexact=email_empresa, nombre__iexact=nombre).first()
            if not user:
                user = User.objects.filter(nombre__iexact=nombre).first()

            if not user:
                AuditoriaLogin.objects.create(email_empresa=email_empresa, usuario=nombre, exitoso=False, ip=ip)
                messages.error(request, 'Empresa o usuario no encontrado.')
            elif user.bloqueado:
                AuditoriaLogin.objects.create(email_empresa=email_empresa, usuario=nombre, exitoso=False, ip=ip)
                messages.error(request, 'Usuario bloqueado. Contacte al administrador.')
            elif user.password == password or check_password(password, user.password):
                user.ultimo_login = timezone.now()
                user.ultimo_login_ip = ip
                user.save(update_fields=['ultimo_login', 'ultimo_login_ip'])

                AuditoriaLogin.objects.create(email_empresa=email_empresa or user.email_empresa, usuario=user.nombre, exitoso=True, ip=ip)

                request.session['user_id'] = user.id
                request.session['user_name'] = user.nombre
                request.session['user_email_empresa'] = user.email_empresa
                request.session['user_role'] = user.rol

                messages.success(request, f'¡Bienvenido de nuevo, {user.nombre}!')
                return redirect('dashboard')
            else:
                AuditoriaLogin.objects.create(email_empresa=email_empresa, usuario=nombre, exitoso=False, ip=ip)
                messages.error(request, 'Contraseña incorrecta.')
        except Exception as e:
            messages.error(request, f'Error al iniciar sesión: {e}')

    return render(request, 'login.html')


def registro_view(request):
    from .models import User
    if request.session.get('user_id'):
        return redirect('dashboard')

    if request.method == 'POST':
        email_empresa = request.POST.get('email_empresa', '').strip()
        nombre = request.POST.get('nombre', '').strip()
        email = request.POST.get('email', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        password = request.POST.get('password', '')

        errores = []
        if not email_empresa: errores.append('El correo de la empresa es obligatorio.')
        if not nombre: errores.append('El nombre de usuario es obligatorio.')
        if not password: errores.append('La contraseña es obligatoria.')

        if User.objects.filter(email_empresa__iexact=email_empresa, nombre__iexact=nombre).exists():
            errores.append('Ya existe un usuario con ese nombre en esa empresa.')

        if errores:
            for error in errores:
                messages.error(request, error)
        else:
            hashed_password = make_password(password)
            user = User.objects.create(
                email_empresa=email_empresa,
                nombre=nombre,
                email=email or email_empresa,
                telefono=telefono,
                password=hashed_password,
                rol='admin',
                bloqueado=False
            )
            request.session['user_id'] = user.id
            request.session['user_name'] = user.nombre
            request.session['user_email_empresa'] = user.email_empresa
            request.session['user_role'] = user.rol
            messages.success(request, f'¡Cuenta creada con éxito! Bienvenido, {user.nombre}.')
            return redirect('dashboard')

    return render(request, 'registro.html')


def logout_view(request):
    request.session.pop('user_id', None)
    request.session.pop('user_name', None)
    request.session.pop('user_email_empresa', None)
    request.session.pop('user_role', None)
    messages.info(request, 'Has cerrado sesión correctamente.')
    return redirect('login')


def seguridad_logins(request):
    from .models import AuditoriaLogin

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    logins = AuditoriaLogin.objects.filter(email_empresa__iexact=user.email_empresa).order_by('-fecha')
    busqueda = request.GET.get('q', '').strip()

    if busqueda:
        logins = logins.filter(
            Q(usuario__icontains=busqueda) |
            Q(ip__icontains=busqueda)
        )

    kpis = {
        'total': logins.count(),
        'exitosos': logins.filter(exitoso=True).count(),
        'fallidos': logins.filter(exitoso=False).count(),
    }

    return render(request, 'seguridad_logins.html', {
        'user': user,
        'logins': logins,
        'busqueda': busqueda,
        'kpis': kpis,
    })



@requiere_permiso('dashboard', NivelAcceso.VIEW)
def dashboard(request):
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, 'Sesión no válida.')
        return redirect('login')

    from .models import Equipo, Empresa, Almacen, CategoriaEquipo

    total_equipos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).count()
    equipos_asignados = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa, estado='asignado')).count()
    equipos_disponibles = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa, estado='disponible')).count()
    equipos_mantenimiento = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa, estado='mantenimiento')).count()
    equipos_baja = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa, estado='baja')).count()

    total_empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa)).count()
    total_almacenes = apply_empresa_filter(request, Almacen.objects.filter(empresa__user__email_empresa=user.email_empresa)).count()
    total_categorias = apply_empresa_filter(request, CategoriaEquipo.objects.filter(user__email_empresa=user.email_empresa)).count()

    equipos_recientes = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).select_related('categoria', 'almacen', 'almacen__empresa').order_by('-fecha_registro', '-id')[:10]

    context = {
        'user': user,
        'total_equipos': total_equipos,
        'equipos_asignados': equipos_asignados,
        'equipos_disponibles': equipos_disponibles,
        'equipos_mantenimiento': equipos_mantenimiento,
        'equipos_baja': equipos_baja,
        'total_empresas': total_empresas,
        'total_almacenes': total_almacenes,
        'total_categorias': total_categorias,
        'equipos_recientes': equipos_recientes,
    }
    return render(request, 'dashboard.html', context)


# ─── Helper y Filtro Global ───────────────────────────────────────────────────

def apply_empresa_filter(request, qs):
    empresa_activa_id = request.session.get('empresa_activa_id')
    if not empresa_activa_id:
        return qs
        
    model_name = qs.model.__name__
    
    if model_name in ['CategoriaEquipo', 'CategoriaProyecto', 'Tecnologia', 'Empresa', 'User', 'AuditoriaLogin']:
        return qs
        
    has_empresa = any(f.name == 'empresa' for f in qs.model._meta.get_fields())
    if has_empresa:
        return qs.filter(empresa_id=empresa_activa_id)
        
    if model_name == 'Mantenimiento':
        return qs.filter(equipo__empresa_id=empresa_activa_id)
    if model_name == 'TicketActualizacion':
        return qs.filter(ticket__empresa_id=empresa_activa_id)
    if model_name == 'DocumentacionRed':
        return qs.filter(equipo__empresa_id=empresa_activa_id)
    if model_name == 'EnlaceRed':
        return qs.filter(origen__equipo__empresa_id=empresa_activa_id)
        
    return qs


def set_empresa_activa(request):
    empresa_id = request.POST.get('empresa_id')
    if empresa_id:
        request.session['empresa_activa_id'] = empresa_id
    else:
        request.session.pop('empresa_activa_id', None)
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


def _get_user(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return None
    try:
        return User.objects.get(id=user_id)
    except User.DoesNotExist:
        return None


def _login_required(view_fn):
    """Decorador simple de sesión."""
    def wrapper(request, *args, **kwargs):
        user = _get_user(request)
        if not user:
            messages.error(request, 'Debe iniciar sesión para acceder al panel.')
            return redirect('login')
        return view_fn(request, *args, user=user, **kwargs)
    wrapper.__name__ = view_fn.__name__
    return wrapper

# ─── Inventario de Equipos & Hardware ─────────────────────────────────────────

@requiere_permiso('equipos', NivelAcceso.VIEW)
def equipos_lista(request):
    from .models import Equipo, CategoriaEquipo, Empresa, Almacen

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    equipos = apply_empresa_filter(request, Equipo.objects.select_related('categoria', 'almacen', 'almacen__empresa').filter(user__email_empresa=user.email_empresa))

    # ── Filtros ──────────────────────────────────────────────────────────────
    empresa_filtro   = request.GET.get('empresa', '')
    almacen_filtro   = request.GET.get('almacen', '')
    estado_filtro    = request.GET.get('estado', '')
    categoria_filtro = request.GET.get('categoria', '')
    busqueda         = request.GET.get('q', '').strip()

    if empresa_filtro:
        equipos = equipos.filter(almacen__empresa__id=empresa_filtro)
    if almacen_filtro:
        equipos = equipos.filter(almacen__id=almacen_filtro)
    if estado_filtro:
        equipos = equipos.filter(estado=estado_filtro)
    if categoria_filtro:
        equipos = equipos.filter(categoria__id=categoria_filtro)
    if busqueda:
        equipos = equipos.filter(
            Q(codigo__icontains=busqueda)
            | Q(nombre__icontains=busqueda)
            | Q(marca__icontains=busqueda)
            | Q(modelo__icontains=busqueda)
            | Q(numero_serie__icontains=busqueda)
            | Q(asignado_a__icontains=busqueda)
            | Q(almacen__nombre__icontains=busqueda)
            | Q(almacen__empresa__nombre__icontains=busqueda)
        )

    # ── KPIs ─────────────────────────────────────────────────────────────────
    todos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa))
    kpis = {
        'total':         todos.count(),
        'disponibles':   todos.filter(estado='disponible').count(),
        'asignados':     todos.filter(estado='asignado').count(),
        'mantenimiento': todos.filter(estado='mantenimiento').count(),
    }

    empresas   = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, activa=True)).order_by('nombre')
    categorias = apply_empresa_filter(request, CategoriaEquipo.objects.filter(user__email_empresa=user.email_empresa))
    almacenes  = apply_empresa_filter(request, Almacen.objects.select_related('empresa').filter(empresa__user__email_empresa=user.email_empresa))

    # Pre-carga de almacenes agrupados por empresa para JS dinámico
    almacenes_json = {}
    for alm in almacenes:
        eid = str(alm.empresa_id)
        almacenes_json.setdefault(eid, []).append({'id': alm.id, 'nombre': alm.nombre})

    # ── Datos para Autocompletado (Datalists) ────────────────────────────────
    nombres_unicos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(nombre='').values_list('nombre', flat=True).distinct().order_by('nombre')
    marcas_unicas = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(marca='').values_list('marca', flat=True).distinct().order_by('marca')
    modelos_unicos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(modelo='').values_list('modelo', flat=True).distinct().order_by('modelo')
    asignados_unicos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(asignado_a='').values_list('asignado_a', flat=True).distinct().order_by('asignado_a')
    departamentos_unicos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(departamento='').values_list('departamento', flat=True).distinct().order_by('departamento')
    
    procesadores_unicos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(procesador='').values_list('procesador', flat=True).distinct().order_by('procesador')
    rams_unicas = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(ram='').values_list('ram', flat=True).distinct().order_by('ram')
    discos_unicos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa)).exclude(disco='').values_list('disco', flat=True).distinct().order_by('disco')

    categorias_pc = list(apply_empresa_filter(request, CategoriaEquipo.objects.filter(user__email_empresa=user.email_empresa, es_pc=True)).values_list('id', flat=True))

    contexto = {
        'user':             user,
        'equipos':          equipos,
        'categorias':       categorias,
        'empresas':         empresas,
        'almacenes':        almacenes,
        'almacenes_json':   json.dumps(almacenes_json),
        'kpis':             kpis,
        'empresa_filtro':   empresa_filtro,
        'almacen_filtro':   almacen_filtro,
        'estado_filtro':    estado_filtro,
        'categoria_filtro': categoria_filtro,
        'busqueda':         busqueda,
        'estados':          Equipo.ESTADO_CHOICES,
        'nombres_unicos':   nombres_unicos,
        'marcas_unicas':    marcas_unicas,
        'modelos_unicos':   modelos_unicos,
        'asignados_unicos': asignados_unicos,
        'departamentos_unicos': departamentos_unicos,
        'procesadores_unicos': procesadores_unicos,
        'rams_unicas':      rams_unicas,
        'discos_unicos':    discos_unicos,
        'categorias_pc_json': json.dumps(categorias_pc),
    }
    return render(request, 'equipos.html', contexto)


@requiere_permiso('equipos', NivelAcceso.MODIFY)
def equipo_nuevo(request):
    from .models import Equipo, CategoriaEquipo, Almacen, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            cat_id = request.POST.get('categoria')
            alm_id = request.POST.get('almacen')
            equipo = Equipo(
                user           = user,
                codigo         = request.POST.get('codigo', '').strip(),
                nombre         = request.POST.get('nombre', '').strip(),
                marca          = request.POST.get('marca', '').strip(),
                modelo         = request.POST.get('modelo', '').strip(),
                numero_serie   = request.POST.get('numero_serie', '').strip(),
                procesador     = request.POST.get('procesador', '').strip(),
                ram            = request.POST.get('ram', '').strip(),
                disco          = request.POST.get('disco', '').strip(),
                categoria      = CategoriaEquipo.objects.get(id=cat_id, user__email_empresa=user.email_empresa) if cat_id else None,
                estado         = request.POST.get('estado', 'disponible'),
                almacen        = Almacen.objects.get(id=alm_id, empresa__user__email_empresa=user.email_empresa) if alm_id else None,
                empresa_id     = Almacen.objects.get(id=alm_id, empresa__user__email_empresa=user.email_empresa).empresa_id if alm_id else request.session.get('empresa_activa_id'),
                ubicacion      = request.POST.get('ubicacion', '').strip(),
                asignado_a     = request.POST.get('asignado_a', '').strip(),
                departamento   = request.POST.get('departamento', '').strip(),
                fecha_compra   = request.POST.get('fecha_compra') or None,
                garantia_hasta = request.POST.get('garantia_hasta') or None,
                ip             = request.POST.get('ip', '').strip(),
                numero_remoto  = request.POST.get('numero_remoto', '').strip(),
                observaciones  = request.POST.get('observaciones', '').strip(),
            )
            equipo.save()
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Equipo',
                entidad_id=equipo.id,
                entidad_nombre=equipo.nombre,
                accion='Creación',
                detalles=f'Se registró el equipo "{equipo.nombre}" con código {equipo.codigo}.'
            )
            messages.success(request, f'Equipo "{equipo.nombre}" registrado con código {equipo.codigo}.')
        except Exception as e:
            messages.error(request, f'Error al registrar: {e}')
    return redirect('equipos_lista')


def equipo_editar(request, pk):
    from .models import Equipo, CategoriaEquipo, Almacen, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    equipo = get_object_or_404(Equipo, pk=pk, user=user)
    if request.method == 'POST':
        try:
            cat_id = request.POST.get('categoria')
            alm_id = request.POST.get('almacen')
            equipo.codigo         = request.POST.get('codigo', equipo.codigo).strip()
            equipo.nombre         = request.POST.get('nombre', '').strip()
            equipo.marca          = request.POST.get('marca', '').strip()
            equipo.modelo         = request.POST.get('modelo', '').strip()
            equipo.numero_serie   = request.POST.get('numero_serie', '').strip()
            equipo.procesador     = request.POST.get('procesador', '').strip()
            equipo.ram            = request.POST.get('ram', '').strip()
            equipo.disco          = request.POST.get('disco', '').strip()
            equipo.categoria      = CategoriaEquipo.objects.get(id=cat_id, user__email_empresa=user.email_empresa) if cat_id else None
            equipo.estado         = request.POST.get('estado', 'disponible')
            equipo.almacen        = Almacen.objects.get(id=alm_id, empresa__user__email_empresa=user.email_empresa) if alm_id else None
            equipo.empresa_id     = equipo.almacen.empresa_id if equipo.almacen else request.session.get('empresa_activa_id')
            equipo.ubicacion      = request.POST.get('ubicacion', '').strip()
            equipo.asignado_a     = request.POST.get('asignado_a', '').strip()
            equipo.departamento   = request.POST.get('departamento', '').strip()
            equipo.fecha_compra   = request.POST.get('fecha_compra') or None
            equipo.garantia_hasta = request.POST.get('garantia_hasta') or None
            equipo.ip             = request.POST.get('ip', '').strip()
            equipo.numero_remoto  = request.POST.get('numero_remoto', '').strip()
            equipo.observaciones  = request.POST.get('observaciones', '').strip()
            equipo.save()
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Equipo',
                entidad_id=equipo.id,
                entidad_nombre=equipo.nombre,
                accion='Edición',
                detalles=f'Se actualizaron los datos del equipo con código {equipo.codigo}.'
            )
            messages.success(request, f'Equipo "{equipo.nombre}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {e}')
    return redirect('equipos_lista')


@requiere_permiso('equipos', NivelAcceso.DELETE)
def equipo_eliminar(request, pk):
    from .models import Equipo, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    equipo = get_object_or_404(Equipo, pk=pk, user=user)
    if request.method == 'POST':
        codigo = equipo.codigo
        nombre = equipo.nombre
        equipo_id = equipo.id
        equipo.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Equipo',
            entidad_id=equipo_id,
            entidad_nombre=nombre,
            accion='Eliminación',
            detalles=f'Se eliminó el equipo "{nombre}" con código {codigo}.'
        )
        messages.success(request, f'Equipo con código "{codigo}" eliminado.')
    return redirect('equipos_lista')


# ─── Reportes / Exportación ───────────────────────────────────────────────────

def _obtener_equipos_filtrados(request):
    from .models import Equipo
    user = _get_user(request)
    if not user: return []
    equipos = apply_empresa_filter(request, Equipo.objects.select_related('categoria', 'almacen', 'almacen__empresa').filter(user__email_empresa=user.email_empresa))

    empresa_id = request.GET.get('empresa', '')
    almacenes_ids = request.GET.getlist('almacenes') # multiple
    tipo = request.GET.get('tipo', 'todos')

    if empresa_id:
        equipos = equipos.filter(almacen__empresa__id=empresa_id)
    
    if almacenes_ids and any(almacenes_ids):
        # Limpiar lista de vacíos si vienen
        almacenes_ids = [a for a in almacenes_ids if a]
        if almacenes_ids:
            equipos = equipos.filter(almacen__id__in=almacenes_ids)

    if tipo == 'pc':
        equipos = equipos.filter(categoria__es_pc=True)
    elif tipo == 'componente':
        equipos = equipos.filter(categoria__es_pc=False)

    return equipos.order_by('almacen__empresa__nombre', 'almacen__nombre', 'nombre')


def exportar_equipos_excel(request):
    import openpyxl
    from django.http import HttpResponse

    user = _get_user(request)
    if not user:
        return redirect('login')

    equipos = _obtener_equipos_filtrados(request)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventario"

    headers = ['Asset Tag', 'Nombre', 'Marca', 'Modelo', 'Serie', 'Categoría', 
               'Estado', 'Empresa', 'Almacén', 'Ubicación', 'Asignado a', 
               'Procesador', 'RAM', 'Disco', 'IP', 'Remoto', 'Observaciones']
    ws.append(headers)

    for eq in equipos:
        ws.append([
            eq.codigo,
            eq.nombre,
            eq.marca,
            eq.modelo,
            eq.numero_serie,
            eq.categoria.nombre if eq.categoria else 'Sin Categoría',
            eq.get_estado_display(),
            eq.almacen.empresa.nombre if eq.almacen else 'N/A',
            eq.almacen.nombre if eq.almacen else 'N/A',
            eq.ubicacion,
            eq.asignado_a,
            eq.procesador,
            eq.ram,
            eq.disco,
            eq.ip,
            eq.numero_remoto,
            eq.observaciones
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="reporte_inventario.xlsx"'
    wb.save(response)
    return response


def exportar_equipos_pdf(request):
    from django.http import HttpResponse
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    user = _get_user(request)
    if not user:
        return redirect('login')

    equipos = _obtener_equipos_filtrados(request)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="reporte_inventario.pdf"'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20)
    elements = []
    styles = getSampleStyleSheet()
    
    elements.append(Paragraph("Reporte de Inventario de Equipos", styles['Title']))
    elements.append(Spacer(1, 12))

    data = [['Asset Tag', 'Nombre', 'Marca / Modelo', 'Categoría', 'Empresa / Almacén', 'Asignado a', 'Estado', 'Red/Remoto', 'Obs.']]
    
    for eq in equipos:
        marca_modelo = f"{eq.marca} {eq.modelo}".strip()
        emp_alm = f"{eq.almacen.empresa.nombre[:15] if eq.almacen else 'N/A'} - {eq.almacen.nombre[:15] if eq.almacen else 'N/A'}"
        red = f"{eq.ip} / {eq.numero_remoto}" if eq.ip or eq.numero_remoto else "-"
        data.append([
            eq.codigo,
            eq.nombre[:25],
            marca_modelo[:20],
            eq.categoria.nombre[:15] if eq.categoria else '-',
            emp_alm,
            eq.asignado_a[:20],
            eq.get_estado_display(),
            red[:25],
            eq.observaciones[:30]
        ])

    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 10),
        ('BACKGROUND', (0,1), (-1,-1), colors.white),
        ('TEXTCOLOR', (0,1), (-1,-1), colors.HexColor('#333333')),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
    ]))

    elements.append(t)
    doc.build(elements)
    
    return response


# ─── Empresas Clientes ─────────────────────────────────────────────────────────

@requiere_permiso('empresas', NivelAcceso.VIEW)
def empresas_lista(request):
    from .models import Empresa

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa)).annotate(
        total_almacenes=Count('almacenes', distinct=True),
        total_equipos=Count('equipos', distinct=True),
    ).order_by('nombre')

    kpis = {
        'total':    apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa)).count(),
        'activas':  apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, activa=True)).count(),
        'almacenes': sum(e.total_almacenes for e in empresas),
        'equipos':   sum(e.total_equipos for e in empresas),
    }

    return render(request, 'empresas.html', {
        'user':     user,
        'empresas': empresas,
        'kpis':     kpis,
    })


@requiere_permiso('empresas', NivelAcceso.MODIFY)
def empresa_nueva(request):
    from .models import Empresa

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            Empresa.objects.create(
                user     = user,
                nombre   = request.POST.get('nombre', '').strip(),
                rif      = request.POST.get('rif', '').strip(),
                contacto = request.POST.get('contacto', '').strip(),
                telefono = request.POST.get('telefono', '').strip(),
                email    = request.POST.get('email', '').strip(),
                activa   = request.POST.get('activa') == 'on',
            )
            messages.success(request, 'Empresa registrada correctamente.')
        except Exception as e:
            messages.error(request, f'Error al registrar la empresa: {e}')
    return redirect('empresas_lista')


def empresa_editar(request, pk):
    from .models import Empresa

    user = _get_user(request)
    if not user:
        return redirect('login')

    empresa = get_object_or_404(Empresa, pk=pk, user=user)
    if request.method == 'POST':
        try:
            empresa.nombre   = request.POST.get('nombre', '').strip()
            empresa.rif      = request.POST.get('rif', '').strip()
            empresa.contacto = request.POST.get('contacto', '').strip()
            empresa.telefono = request.POST.get('telefono', '').strip()
            empresa.email    = request.POST.get('email', '').strip()
            empresa.activa   = request.POST.get('activa') == 'on'
            empresa.save()
            messages.success(request, f'Empresa "{empresa.nombre}" actualizada.')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {e}')
    return redirect('empresas_lista')


@requiere_permiso('empresas', NivelAcceso.DELETE)
def empresa_eliminar(request, pk):
    from .models import Empresa

    user = _get_user(request)
    if not user:
        return redirect('login')

    empresa = get_object_or_404(Empresa, pk=pk, user=user)
    if request.method == 'POST':
        nombre = empresa.nombre
        empresa.delete()
        messages.success(request, f'Empresa "{nombre}" eliminada.')
    return redirect('empresas_lista')


# ─── Almacenes ────────────────────────────────────────────────────────────────

@requiere_permiso('almacenes', NivelAcceso.VIEW)
def almacenes_lista(request):
    from .models import Almacen, Empresa

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    empresa_filtro = request.GET.get('empresa', '')
    almacenes = apply_empresa_filter(request, Almacen.objects.select_related('empresa').filter(empresa__user__email_empresa=user.email_empresa)).annotate(
        total_equipos=Count('equipo')
    )
    if empresa_filtro:
        almacenes = almacenes.filter(empresa__id=empresa_filtro)

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, activa=True)).order_by('nombre')

    kpis = {
        'total':    apply_empresa_filter(request, Almacen.objects.filter(empresa__user__email_empresa=user.email_empresa)).count(),
        'empresas': apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, activa=True)).count(),
        'equipos':  sum(a.total_equipos for a in almacenes),
    }

    return render(request, 'almacenes.html', {
        'user':            user,
        'almacenes':       almacenes,
        'empresas':        empresas,
        'empresa_filtro':  empresa_filtro,
        'kpis':            kpis,
    })


@requiere_permiso('almacenes', NivelAcceso.MODIFY)
def almacen_nuevo(request):
    from .models import Almacen, Empresa

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            Almacen.objects.create(
                empresa     = Empresa.objects.get(id=emp_id, user__email_empresa=user.email_empresa),
                tipo        = request.POST.get('tipo', 'almacen'),
                nombre      = request.POST.get('nombre', '').strip(),
                direccion   = request.POST.get('direccion', '').strip(),
                ciudad      = request.POST.get('ciudad', '').strip(),
                responsable = request.POST.get('responsable', '').strip(),
            )
            messages.success(request, 'Almacén creado correctamente.')
        except Exception as e:
            messages.error(request, f'Error al crear el almacén: {e}')
    return redirect('almacenes_lista')


def almacen_editar(request, pk):
    from .models import Almacen, Empresa

    user = _get_user(request)
    if not user:
        return redirect('login')

    almacen = get_object_or_404(Almacen, pk=pk, empresa__user=user)
    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            almacen.empresa     = Empresa.objects.get(id=emp_id, user__email_empresa=user.email_empresa)
            almacen.tipo        = request.POST.get('tipo', 'almacen')
            almacen.nombre      = request.POST.get('nombre', '').strip()
            almacen.direccion   = request.POST.get('direccion', '').strip()
            almacen.ciudad      = request.POST.get('ciudad', '').strip()
            almacen.responsable = request.POST.get('responsable', '').strip()
            almacen.save()
            messages.success(request, f'Almacén "{almacen.nombre}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {e}')
    return redirect('almacenes_lista')


@requiere_permiso('almacenes', NivelAcceso.DELETE)
def almacen_eliminar(request, pk):
    from .models import Almacen

    user = _get_user(request)
    if not user:
        return redirect('login')

    almacen = get_object_or_404(Almacen, pk=pk, empresa__user=user)
    if request.method == 'POST':
        nombre = almacen.nombre
        almacen.delete()
        messages.success(request, f'Almacén "{nombre}" eliminado.')
    return redirect('almacenes_lista')


# ─── Categorías de Equipos ────────────────────────────────────────────────────

@requiere_permiso('categorias', NivelAcceso.VIEW)
def categorias_lista(request):
    from .models import CategoriaEquipo

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    categorias = apply_empresa_filter(request, CategoriaEquipo.objects.filter(user__email_empresa=user.email_empresa)).annotate(
        total_equipos=Count('equipo')
    ).order_by('nombre')

    kpis = {
        'total': categorias.count(),
        'pcs':   categorias.filter(es_pc=True).count(),
        'otros': categorias.filter(es_pc=False).count(),
    }

    return render(request, 'categorias.html', {
        'user':       user,
        'categorias': categorias,
        'kpis':       kpis,
    })


@requiere_permiso('categorias', NivelAcceso.MODIFY)
def categoria_nueva(request):
    from .models import CategoriaEquipo

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            CategoriaEquipo.objects.create(
                user = user,
                nombre = request.POST.get('nombre', '').strip(),
                icono  = request.POST.get('icono', 'fa-desktop').strip(),
                es_pc  = request.POST.get('es_pc') == 'on',
                es_consumible = request.POST.get('es_consumible') == 'on',
            )
            messages.success(request, 'Categoría creada correctamente.')
        except Exception as e:
            messages.error(request, f'Error al crear la categoría: {e}')
    return redirect('categorias_lista')


def categoria_editar(request, pk):
    from .models import CategoriaEquipo

    user = _get_user(request)
    if not user:
        return redirect('login')

    categoria = get_object_or_404(CategoriaEquipo, pk=pk, user=user)
    if request.method == 'POST':
        try:
            categoria.nombre = request.POST.get('nombre', '').strip()
            categoria.icono  = request.POST.get('icono', 'fa-desktop').strip()
            categoria.es_pc  = request.POST.get('es_pc') == 'on'
            categoria.es_consumible = request.POST.get('es_consumible') == 'on'
            categoria.save()
            messages.success(request, f'Categoría "{categoria.nombre}" actualizada.')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {e}')
    return redirect('categorias_lista')


@requiere_permiso('categorias', NivelAcceso.DELETE)
def categoria_eliminar(request, pk):
    from .models import CategoriaEquipo

    user = _get_user(request)
    if not user:
        return redirect('login')

    categoria = get_object_or_404(CategoriaEquipo, pk=pk, user=user)
    if request.method == 'POST':
        nombre = categoria.nombre
        categoria.delete()
        messages.success(request, f'Categoría "{nombre}" eliminada.')
    return redirect('categorias_lista')


# ─── Consumibles ──────────────────────────────────────────────────────────────

def _obtener_consumibles_filtrados(request):
    from .models import Consumible
    from django.db.models import Q

    busqueda         = request.GET.get('q', '').strip()
    empresa_filtro   = request.GET.get('empresa', '')
    almacen_filtro   = request.GET.get('almacen', '')
    categoria_filtro = request.GET.get('categoria', '')

    user = _get_user(request)
    if not user: return []

    consumibles = apply_empresa_filter(request, Consumible.objects.select_related('categoria', 'almacen', 'almacen__empresa').filter(user__email_empresa=user.email_empresa))

    if empresa_filtro:
        consumibles = consumibles.filter(almacen__empresa_id=empresa_filtro)
    if almacen_filtro:
        consumibles = consumibles.filter(almacen_id=almacen_filtro)
    if categoria_filtro:
        consumibles = consumibles.filter(categoria_id=categoria_filtro)
    
    if busqueda:
        consumibles = consumibles.filter(
            Q(nombre__icontains=busqueda)
            | Q(marca__icontains=busqueda)
            | Q(modelo__icontains=busqueda)
        )
    return consumibles


@requiere_permiso('consumibles', NivelAcceso.VIEW)
def consumibles_lista(request):
    from .models import Consumible, CategoriaEquipo, Almacen, Empresa

    user = _get_user(request)
    if not user:
        return redirect('login')

    # Filtros
    busqueda         = request.GET.get('q', '').strip()
    empresa_filtro   = request.GET.get('empresa', '')
    almacen_filtro   = request.GET.get('almacen', '')
    categoria_filtro = request.GET.get('categoria', '')

    consumibles = _obtener_consumibles_filtrados(request)

    todos = apply_empresa_filter(request, Consumible.objects.filter(user__email_empresa=user.email_empresa))
    kpis = {
        'total': todos.count(),
        'bajo_stock': sum(1 for c in todos if c.stock_bajo()),
    }

    empresas   = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, activa=True)).order_by('nombre')
    categorias = apply_empresa_filter(request, CategoriaEquipo.objects.filter(user__email_empresa=user.email_empresa, es_consumible=True)).order_by('nombre')
    almacenes  = apply_empresa_filter(request, Almacen.objects.select_related('empresa').filter(empresa__user__email_empresa=user.email_empresa))

    almacenes_json = {}
    for alm in almacenes:
        eid = str(alm.empresa_id)
        almacenes_json.setdefault(eid, []).append({'id': alm.id, 'nombre': alm.nombre})

    contexto = {
        'user':             user,
        'consumibles':      consumibles,
        'categorias':       categorias,
        'empresas':         empresas,
        'almacenes':        almacenes,
        'almacenes_json':   json.dumps(almacenes_json),
        'kpis':             kpis,
        'empresa_filtro':   empresa_filtro,
        'almacen_filtro':   almacen_filtro,
        'categoria_filtro': categoria_filtro,
        'busqueda':         busqueda,
    }
    return render(request, 'consumibles.html', contexto)


@requiere_permiso('consumibles', NivelAcceso.MODIFY)
def consumible_nuevo(request):
    from .models import Consumible, CategoriaEquipo, Almacen, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            cat_id = request.POST.get('categoria')
            alm_id = request.POST.get('almacen')
            consumible = Consumible(
                user            = user,
                nombre          = request.POST.get('nombre', '').strip(),
                marca           = request.POST.get('marca', '').strip(),
                modelo          = request.POST.get('modelo', '').strip(),
                cantidad        = int(request.POST.get('cantidad', 0) or 0),
                cantidad_minima = int(request.POST.get('cantidad_minima', 0) or 0),
                categoria       = CategoriaEquipo.objects.get(id=cat_id, user__email_empresa=user.email_empresa) if cat_id else None,
                almacen         = Almacen.objects.get(id=alm_id, empresa__user__email_empresa=user.email_empresa) if alm_id else None,
                empresa_id      = Almacen.objects.get(id=alm_id, empresa__user__email_empresa=user.email_empresa).empresa_id if alm_id else request.session.get('empresa_activa_id'),
                ubicacion       = request.POST.get('ubicacion', '').strip(),
                observaciones   = request.POST.get('observaciones', '').strip(),
            )
            consumible.save()
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Consumible',
                entidad_id=consumible.id,
                entidad_nombre=consumible.nombre,
                accion='Creación',
                detalles=f'Se registró el consumible "{consumible.nombre}" con {consumible.cantidad} unidades.'
            )
            messages.success(request, f'Consumible "{consumible.nombre}" registrado correctamente.')
        except Exception as e:
            messages.error(request, f'Error al registrar: {e}')
    return redirect('consumibles_lista')


def consumible_editar(request, pk):
    from .models import Consumible, CategoriaEquipo, Almacen, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    consumible = get_object_or_404(Consumible, pk=pk, user=user)
    if request.method == 'POST':
        try:
            cat_id = request.POST.get('categoria')
            alm_id = request.POST.get('almacen')
            
            consumible.nombre          = request.POST.get('nombre', '').strip()
            consumible.marca           = request.POST.get('marca', '').strip()
            consumible.modelo          = request.POST.get('modelo', '').strip()
            consumible.cantidad        = int(request.POST.get('cantidad', 0) or 0)
            consumible.cantidad_minima = int(request.POST.get('cantidad_minima', 0) or 0)
            consumible.categoria       = CategoriaEquipo.objects.get(id=cat_id, user__email_empresa=user.email_empresa) if cat_id else None
            consumible.almacen         = Almacen.objects.get(id=alm_id, empresa__user__email_empresa=user.email_empresa) if alm_id else None
            consumible.empresa_id      = consumible.almacen.empresa_id if consumible.almacen else request.session.get('empresa_activa_id')
            consumible.ubicacion       = request.POST.get('ubicacion', '').strip()
            consumible.observaciones   = request.POST.get('observaciones', '').strip()
            
            consumible.save()
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Consumible',
                entidad_id=consumible.id,
                entidad_nombre=consumible.nombre,
                accion='Edición',
                detalles=f'Se actualizaron los datos del consumible "{consumible.nombre}".'
            )
            messages.success(request, f'Consumible "{consumible.nombre}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {e}')
    return redirect('consumibles_lista')


def consumible_ajustar(request, pk):
    from .models import Consumible, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    consumible = get_object_or_404(Consumible, pk=pk, user=user)
    if request.method == 'POST':
        try:
            ajuste = int(request.POST.get('ajuste_cantidad', 0) or 0)
            tipo_ajuste = request.POST.get('tipo_ajuste', 'ingreso') # 'ingreso' o 'salida'
            
            if tipo_ajuste == 'salida':
                if consumible.cantidad >= ajuste:
                    consumible.cantidad -= ajuste
                    messages.success(request, f'Salida de {ajuste} unidades de "{consumible.nombre}" registrada.')
                else:
                    messages.error(request, f'Error: No hay suficiente stock para descontar {ajuste} unidades.')
                    return redirect('consumibles_lista')
            else:
                consumible.cantidad += ajuste
                messages.success(request, f'Ingreso de {ajuste} unidades de "{consumible.nombre}" registrado.')
                
            consumible.save()
            
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Consumible',
                entidad_id=consumible.id,
                entidad_nombre=consumible.nombre,
                accion='Ajuste de Stock',
                detalles=f'{"Ingreso" if tipo_ajuste == "ingreso" else "Salida"} de {ajuste} unidades. Nuevo stock: {consumible.cantidad}.'
            )
        except Exception as e:
            messages.error(request, f'Error al ajustar stock: {e}')
    return redirect('consumibles_lista')


@requiere_permiso('consumibles', NivelAcceso.DELETE)
def consumible_eliminar(request, pk):
    from .models import Consumible, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    consumible = get_object_or_404(Consumible, pk=pk, user=user)
    if request.method == 'POST':
        nombre = consumible.nombre
        cons_id = consumible.id
        consumible.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Consumible',
            entidad_id=cons_id,
            entidad_nombre=nombre,
            accion='Eliminación',
            detalles=f'Se eliminó el consumible "{nombre}".'
        )
        messages.success(request, f'Consumible "{nombre}" eliminado.')
    return redirect('consumibles_lista')


def exportar_consumibles_excel(request):
    import openpyxl
    from django.http import HttpResponse

    user = _get_user(request)
    if not user:
        return redirect('login')

    consumibles = _obtener_consumibles_filtrados(request)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventario de Consumibles"

    headers = ['Nombre', 'Marca', 'Modelo', 'Categoría', 'Empresa', 'Almacén', 'Ubicación', 'Stock Actual', 'Stock Mínimo', 'Estado']
    ws.append(headers)

    for cons in consumibles:
        estado = "Bajo Stock" if cons.stock_bajo() else "OK"
        ws.append([
            cons.nombre,
            cons.marca,
            cons.modelo,
            cons.categoria.nombre if cons.categoria else 'Sin Categoría',
            cons.almacen.empresa.nombre if cons.almacen else 'N/A',
            cons.almacen.nombre if cons.almacen else 'N/A',
            cons.ubicacion,
            cons.cantidad,
            cons.cantidad_minima,
            estado
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="reporte_consumibles.xlsx"'
    wb.save(response)
    return response


def exportar_consumibles_pdf(request):
    from django.http import HttpResponse
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    user = _get_user(request)
    if not user:
        return redirect('login')

    consumibles = _obtener_consumibles_filtrados(request)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="reporte_consumibles.pdf"'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20)
    elements = []
    styles = getSampleStyleSheet()
    
    elements.append(Paragraph("Reporte de Inventario de Consumibles", styles['Title']))
    elements.append(Spacer(1, 12))

    data = [['Nombre', 'Marca / Modelo', 'Categoría', 'Empresa / Almacén', 'Ubicación', 'Stock', 'Stock Mín.', 'Estado']]
    
    for cons in consumibles:
        marca_modelo = f"{cons.marca} {cons.modelo}".strip()
        emp_alm = f"{cons.almacen.empresa.nombre[:15] if cons.almacen else 'N/A'} - {cons.almacen.nombre[:15] if cons.almacen else 'N/A'}"
        estado = "Bajo Stock" if cons.stock_bajo() else "OK"
        data.append([
            cons.nombre[:25],
            marca_modelo[:20],
            cons.categoria.nombre[:15] if cons.categoria else '-',
            emp_alm,
            cons.ubicacion[:15],
            str(cons.cantidad),
            str(cons.cantidad_minima),
            estado
        ])

    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 10),
        ('BACKGROUND', (0,1), (-1,-1), colors.white),
        ('TEXTCOLOR', (0,1), (-1,-1), colors.HexColor('#333333')),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
    ]))

    elements.append(t)
    doc.build(elements)
    
    return response


# ─── API JSON ─────────────────────────────────────────────────────────────────

def api_almacenes_empresa(request, empresa_id):
    """Retorna JSON con los almacenes de una empresa para selects dinámicos."""
    from .models import Almacen

    if not _get_user(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)

    almacenes = list(
        Almacen.objects.filter(empresa_id=empresa_id).values('id', 'nombre').order_by('nombre')
    )
    return JsonResponse({'almacenes': almacenes})


# ─── Historial / Auditoría de Movimientos ─────────────────────────────────────

def _obtener_auditoria_filtrada(request, user):
    from .models import HistorialMovimiento

    qs = apply_empresa_filter(request, HistorialMovimiento.objects.filter(user__email_empresa=user.email_empresa))
    busqueda = request.GET.get('q', '').strip()
    modulo_filtro = request.GET.get('modulo', '')
    accion_filtro = request.GET.get('accion', '')

    if busqueda:
        qs = qs.filter(
            Q(entidad_nombre__icontains=busqueda) |
            Q(detalles__icontains=busqueda) |
            Q(modulo__icontains=busqueda) |
            Q(accion__icontains=busqueda)
        )
    if modulo_filtro:
        qs = qs.filter(modulo=modulo_filtro)
    if accion_filtro:
        qs = qs.filter(accion=accion_filtro)

    return qs.order_by('-fecha')


@requiere_permiso('historial', NivelAcceso.VIEW)
def historial_movimientos(request):
    from .models import HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    historial = _obtener_auditoria_filtrada(request, user)
    todas = apply_empresa_filter(request, HistorialMovimiento.objects.filter(user__email_empresa=user.email_empresa))

    kpis = {
        'total': todas.count(),
        'creaciones': todas.filter(Q(accion__icontains='Creación') | Q(accion__icontains='Registro')).count(),
        'ediciones': todas.filter(Q(accion__icontains='Edición') | Q(accion__icontains='Actualización')).count(),
        'eliminaciones': todas.filter(accion__icontains='Eliminación').count(),
    }

    modulos_disponibles = todas.values_list('modulo', flat=True).distinct().order_by('modulo')
    acciones_disponibles = todas.values_list('accion', flat=True).distinct().order_by('accion')

    return render(request, 'historial.html', {
        'current_user': user,
        'user': user,
        'historial': historial,
        'kpis': kpis,
        'busqueda': request.GET.get('q', '').strip(),
        'modulo_filtro': request.GET.get('modulo', ''),
        'accion_filtro': request.GET.get('accion', ''),
        'modulos_disponibles': [m for m in modulos_disponibles if m],
        'acciones_disponibles': [a for a in acciones_disponibles if a],
    })


def exportar_auditoria_excel(request):
    import openpyxl
    from django.http import HttpResponse

    user = _get_user(request)
    if not user:
        return redirect('login')

    historial = _obtener_auditoria_filtrada(request, user)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Auditoría"

    headers = ['Fecha', 'Hora', 'Módulo', 'Acción', 'Entidad', 'Detalles']
    ws.append(headers)

    for r in historial:
        ws.append([
            r.fecha.strftime('%Y-%m-%d'),
            r.fecha.strftime('%H:%M:%S'),
            r.modulo,
            r.accion,
            r.entidad_nombre,
            r.detalles,
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="auditoria_movimientos.xlsx"'
    wb.save(response)
    return response


def exportar_auditoria_pdf(request):
    from django.http import HttpResponse
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    user = _get_user(request)
    if not user:
        return redirect('login')

    historial = _obtener_auditoria_filtrada(request, user)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="auditoria_movimientos.pdf"'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    elements = []

    styles = getSampleStyleSheet()
    title_style = styles['Heading1']
    title_style.textColor = colors.HexColor('#0f172a')

    elements.append(Paragraph("Reporte de Auditoría de Movimientos", title_style))
    elements.append(Paragraph(f"Usuario: {user.nombre} | Fecha de Generación: {timezone.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 15))

    data = [['Fecha', 'Módulo', 'Acción', 'Entidad', 'Detalles']]
    for r in historial:
        data.append([
            r.fecha.strftime('%d/%m/%Y %H:%M'),
            r.modulo,
            r.accion,
            r.entidad_nombre,
            r.detalles[:60] + ('...' if len(r.detalles) > 60 else '')
        ])

    table = Table(data, colWidths=[100, 90, 90, 160, 280])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8fafc')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
    ]))

    elements.append(table)
    doc.build(elements)
    return response



# ─── Perfil de Usuario ────────────────────────────────────────────────────────

def perfil_usuario(request):
    from django.contrib.auth.hashers import make_password, check_password

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        email_empresa = request.POST.get('email_empresa', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        password_actual = request.POST.get('password_actual', '')
        password_nueva = request.POST.get('password_nueva', '')

        # Validaciones de existencia de nombre y correo
        from .models import User

        if nombre != user.nombre and User.objects.filter(email_empresa=user.email_empresa, nombre__iexact=nombre).exists():
            messages.error(request, 'El nombre de usuario ya está en uso en esta cuenta.')
            return redirect('perfil')
            
        if user.rol == 'admin' and email_empresa != user.email_empresa:
            if User.objects.filter(email_empresa__iexact=email_empresa).exclude(email_empresa=user.email_empresa).exists():
                messages.error(request, 'Este correo de empresa ya está registrado por otra cuenta.')
                return redirect('perfil')

        user.nombre = nombre
        user.telefono = telefono

        if password_nueva:
            if not password_actual:
                messages.error(request, 'Debe ingresar su contraseña actual para cambiarla.')
            elif user.password == password_actual or check_password(password_actual, user.password):
                user.password = make_password(password_nueva)
                messages.success(request, 'Contraseña actualizada correctamente.')
            else:
                messages.error(request, 'La contraseña actual es incorrecta.')
                return redirect('perfil')

        try:
            if user.rol == 'admin' and email_empresa != user.email_empresa:
                old_email_empresa = user.email_empresa
                # Update all users under this company email
                User.objects.filter(email_empresa=old_email_empresa).update(email_empresa=email_empresa)
                # Update all login audit records for this company
                from .models import AuditoriaLogin
                AuditoriaLogin.objects.filter(email_empresa=old_email_empresa).update(email_empresa=email_empresa)
                
                # Since .update() doesn't affect the current instance in memory if it was part of the queryset:
                user.email_empresa = email_empresa
                request.session['user_email_empresa'] = email_empresa

            pin_seguridad = request.POST.get('pin_seguridad', '')
            if pin_seguridad:
                user.pin_seguridad = make_password(pin_seguridad)
            elif 'pin_seguridad' in request.POST and not pin_seguridad:
                user.pin_seguridad = None

            user.save()
            request.session['user_name'] = user.nombre
            messages.success(request, 'Perfil actualizado correctamente.')
        except Exception as e:
            messages.error(request, f'Error al actualizar el perfil: {e}')

        return redirect('perfil')

    return render(request, 'perfil.html', {
        'current_user': user,
        'user': user
    })


# ─── Proveedores & Garantías ──────────────────────────────────────────────────

def proveedores_lista(request):
    from .models import Proveedor, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    proveedores = apply_empresa_filter(request, Proveedor.objects.filter(user__email_empresa=user.email_empresa)).select_related('empresa')
    busqueda = request.GET.get('q', '').strip()
    empresa_id = request.GET.get('empresa', '')

    if busqueda:
        proveedores = proveedores.filter(
            Q(nombre__icontains=busqueda) |
            Q(contacto__icontains=busqueda) |
            Q(email__icontains=busqueda) |
            Q(telefono__icontains=busqueda)
        )
    if empresa_id:
        proveedores = proveedores.filter(empresa_id=empresa_id)

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa))

    kpis = {
        'total': apply_empresa_filter(request, Proveedor.objects.filter(user__email_empresa=user.email_empresa)).count(),
        'con_contacto': apply_empresa_filter(request, Proveedor.objects.filter(user__email_empresa=user.email_empresa)).exclude(contacto='').count(),
        'con_email': apply_empresa_filter(request, Proveedor.objects.filter(user__email_empresa=user.email_empresa)).exclude(email='').count(),
    }

    return render(request, 'proveedores.html', {
        'user': user,
        'proveedores': proveedores,
        'empresas': empresas,
        'busqueda': busqueda,
        'empresa_filtro': empresa_id,
        'kpis': kpis,
    })


def proveedor_nuevo(request):
    from .models import Proveedor, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            prov = Proveedor.objects.create(
                user=user,
                nombre=request.POST.get('nombre', '').strip(),
                contacto=request.POST.get('contacto', '').strip(),
                telefono=request.POST.get('telefono', '').strip(),
                email=request.POST.get('email', '').strip(),
                empresa=apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None,
                notas=request.POST.get('notas', '').strip(),
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Proveedor',
                entidad_id=prov.id,
                entidad_nombre=prov.nombre,
                accion='Creación',
                detalles=f'Proveedor {prov.nombre} creado.'
            )
            messages.success(request, f'Proveedor "{prov.nombre}" registrado.')
        except Exception as e:
            messages.error(request, f'Error al registrar proveedor: {e}')
    return redirect('proveedores_lista')


def proveedor_editar(request, pk):
    from .models import Proveedor, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    prov = get_object_or_404(Proveedor, pk=pk, user=user)
    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            prov.nombre = request.POST.get('nombre', '').strip()
            prov.contacto = request.POST.get('contacto', '').strip()
            prov.telefono = request.POST.get('telefono', '').strip()
            prov.email = request.POST.get('email', '').strip()
            prov.empresa = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None
            prov.notas = request.POST.get('notas', '').strip()
            prov.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Proveedor',
                entidad_id=prov.id,
                entidad_nombre=prov.nombre,
                accion='Edición',
                detalles=f'Proveedor {prov.nombre} actualizado.'
            )
            messages.success(request, f'Proveedor "{prov.nombre}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al editar proveedor: {e}')
    return redirect('proveedores_lista')


def proveedor_eliminar(request, pk):
    from .models import Proveedor, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    prov = get_object_or_404(Proveedor, pk=pk, user=user)
    if request.method == 'POST':
        nombre = prov.nombre
        prov.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Proveedor',
            entidad_id=pk,
            entidad_nombre=nombre,
            accion='Eliminación',
            detalles=f'Proveedor {nombre} eliminado.'
        )
        messages.success(request, f'Proveedor "{nombre}" eliminado.')
    return redirect('proveedores_lista')


# ─── Licencias & Software ─────────────────────────────────────────────────────

def licencias_lista(request):
    from .models import LicenciaSoftware, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    licencias = apply_empresa_filter(request, LicenciaSoftware.objects.filter(user__email_empresa=user.email_empresa)).select_related('empresa')
    busqueda = request.GET.get('q', '').strip()
    tipo_filtro = request.GET.get('tipo', '')

    if busqueda:
        licencias = licencias.filter(
            Q(nombre__icontains=busqueda) |
            Q(proveedor_vendor__icontains=busqueda)
        )
    if tipo_filtro:
        licencias = licencias.filter(tipo_licencia=tipo_filtro)

    todas = apply_empresa_filter(request, LicenciaSoftware.objects.filter(user__email_empresa=user.email_empresa))
    total_asig = sum(l.licencias_usadas for l in todas)
    total_tot = sum(l.total_licencias for l in todas)

    kpis = {
        'total': todas.count(),
        'usadas': total_asig,
        'disponibles': max(0, total_tot - total_asig),
        'expiradas': todas.filter(fecha_expiracion__lt=timezone.now().date()).count(),
    }

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa))

    return render(request, 'licencias.html', {
        'user': user,
        'licencias': licencias,
        'empresas': empresas,
        'busqueda': busqueda,
        'tipo_filtro': tipo_filtro,
        'tipos': LicenciaSoftware.TIPO_CHOICES,
        'kpis': kpis,
    })


def licencia_nueva(request):
    from .models import LicenciaSoftware, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            lic = LicenciaSoftware.objects.create(
                user=user,
                nombre=request.POST.get('nombre', '').strip(),
                proveedor_vendor=request.POST.get('proveedor_vendor', '').strip(),
                tipo_licencia=request.POST.get('tipo_licencia', 'Suscripción'),
                total_licencias=int(request.POST.get('total_licencias', 1)),
                licencias_usadas=int(request.POST.get('licencias_usadas', 0)),
                empresa=apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None,
                fecha_compra=request.POST.get('fecha_compra') or None,
                fecha_expiracion=request.POST.get('fecha_expiracion') or None,
                costo=request.POST.get('costo', '').strip(),
                observaciones=request.POST.get('observaciones', '').strip(),
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Licencia',
                entidad_id=lic.id,
                entidad_nombre=lic.nombre,
                accion='Creación',
                detalles=f'Licencia {lic.nombre} agregada.'
            )
            messages.success(request, f'Licencia "{lic.nombre}" registrada.')
        except Exception as e:
            messages.error(request, f'Error al guardar licencia: {e}')
    return redirect('licencias_lista')


def licencia_editar(request, pk):
    from .models import LicenciaSoftware, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    lic = get_object_or_404(LicenciaSoftware, pk=pk, user=user)
    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            lic.nombre = request.POST.get('nombre', '').strip()
            lic.proveedor_vendor = request.POST.get('proveedor_vendor', '').strip()
            lic.tipo_licencia = request.POST.get('tipo_licencia', 'Suscripción')
            lic.total_licencias = int(request.POST.get('total_licencias', 1))
            lic.licencias_usadas = int(request.POST.get('licencias_usadas', 0))
            lic.empresa = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None
            lic.fecha_compra = request.POST.get('fecha_compra') or None
            lic.fecha_expiracion = request.POST.get('fecha_expiracion') or None
            lic.costo = request.POST.get('costo', '').strip()
            lic.observaciones = request.POST.get('observaciones', '').strip()
            lic.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Licencia',
                entidad_id=lic.id,
                entidad_nombre=lic.nombre,
                accion='Edición',
                detalles=f'Licencia {lic.nombre} actualizada.'
            )
            messages.success(request, f'Licencia "{lic.nombre}" actualizada.')
        except Exception as e:
            messages.error(request, f'Error al editar licencia: {e}')
    return redirect('licencias_lista')


def licencia_eliminar(request, pk):
    from .models import LicenciaSoftware, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    lic = get_object_or_404(LicenciaSoftware, pk=pk, user=user)
    if request.method == 'POST':
        nombre = lic.nombre
        lic.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Licencia',
            entidad_id=pk,
            entidad_nombre=nombre,
            accion='Eliminación',
            detalles=f'Licencia {nombre} eliminada.'
        )
        messages.success(request, f'Licencia "{nombre}" eliminada.')
    return redirect('licencias_lista')


# ─── Mantenimiento Programado ─────────────────────────────────────────────────

def mantenimiento_lista(request):
    from .models import Mantenimiento, Equipo, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    mantenimientos = apply_empresa_filter(request, Mantenimiento.objects.filter(user__email_empresa=user.email_empresa)).select_related('equipo')
    busqueda = request.GET.get('q', '').strip()
    estado_filtro = request.GET.get('estado', '')

    if busqueda:
        mantenimientos = mantenimientos.filter(
            Q(titulo__icontains=busqueda) |
            Q(responsable__icontains=busqueda) |
            Q(equipo__nombre__icontains=busqueda)
        )
    if estado_filtro:
        mantenimientos = mantenimientos.filter(estado=estado_filtro)

    todos = apply_empresa_filter(request, Mantenimiento.objects.filter(user__email_empresa=user.email_empresa))
    kpis = {
        'total': todos.count(),
        'programados': todos.filter(estado='Programado').count(),
        'en_curso': todos.filter(estado='En curso').count(),
        'realizados': todos.filter(estado='Realizado').count(),
        'vencidos': todos.filter(estado='Vencido').count(),
    }

    equipos = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa))

    return render(request, 'mantenimiento.html', {
        'user': user,
        'mantenimientos': mantenimientos,
        'equipos': equipos,
        'busqueda': busqueda,
        'estado_filtro': estado_filtro,
        'estados': Mantenimiento.ESTADO_CHOICES,
        'tipos': Mantenimiento.TIPO_CHOICES,
        'kpis': kpis,
    })


def mantenimiento_nuevo(request):
    from .models import Mantenimiento, Equipo, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            eq_id = request.POST.get('equipo')
            maint = Mantenimiento.objects.create(
                user=user,
                titulo=request.POST.get('titulo', '').strip(),
                tipo=request.POST.get('tipo', 'Preventivo'),
                equipo=apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa, id=eq_id)).first() if eq_id else None,
                frecuencia_dias=int(request.POST.get('frecuencia_dias', 30)),
                ultima_fecha=request.POST.get('ultima_fecha') or None,
                proxima_fecha=request.POST.get('proxima_fecha') or None,
                responsable=request.POST.get('responsable', '').strip(),
                estado=request.POST.get('estado', 'Programado'),
                notas=request.POST.get('notas', '').strip(),
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Mantenimiento',
                entidad_id=maint.id,
                entidad_nombre=maint.titulo,
                accion='Creación',
                detalles=f'Mantenimiento {maint.titulo} programado.'
            )
            messages.success(request, f'Mantenimiento "{maint.titulo}" registrado.')
        except Exception as e:
            messages.error(request, f'Error al registrar mantenimiento: {e}')
    return redirect('mantenimiento_lista')


def mantenimiento_editar(request, pk):
    from .models import Mantenimiento, Equipo, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    maint = get_object_or_404(Mantenimiento, pk=pk, user=user)
    if request.method == 'POST':
        try:
            eq_id = request.POST.get('equipo')
            maint.titulo = request.POST.get('titulo', '').strip()
            maint.tipo = request.POST.get('tipo', 'Preventivo')
            maint.equipo = apply_empresa_filter(request, Equipo.objects.filter(user__email_empresa=user.email_empresa, id=eq_id)).first() if eq_id else None
            maint.frecuencia_dias = int(request.POST.get('frecuencia_dias', 30))
            maint.ultima_fecha = request.POST.get('ultima_fecha') or None
            maint.proxima_fecha = request.POST.get('proxima_fecha') or None
            maint.responsable = request.POST.get('responsable', '').strip()
            maint.estado = request.POST.get('estado', 'Programado')
            maint.notas = request.POST.get('notas', '').strip()
            maint.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Mantenimiento',
                entidad_id=maint.id,
                entidad_nombre=maint.titulo,
                accion='Edición',
                detalles=f'Mantenimiento {maint.titulo} actualizado.'
            )
            messages.success(request, f'Mantenimiento "{maint.titulo}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al editar mantenimiento: {e}')
    return redirect('mantenimiento_lista')


def mantenimiento_realizado(request, pk):
    from .models import Mantenimiento, HistorialMovimiento
    from datetime import timedelta

    user = _get_user(request)
    if not user:
        return redirect('login')

    maint = get_object_or_404(Mantenimiento, pk=pk, user=user)
    today = timezone.now().date()
    maint.ultima_fecha = today
    maint.proxima_fecha = today + timedelta(days=maint.frecuencia_dias)
    maint.estado = 'Realizado'
    maint.save()

    HistorialMovimiento.objects.create(
        user=user,
        modulo='Mantenimiento',
        entidad_id=maint.id,
        entidad_nombre=maint.titulo,
        accion='Ejecución',
        detalles=f'Mantenimiento {maint.titulo} marcado como realizado. Próxima fecha: {maint.proxima_fecha}'
    )
    messages.success(request, f'Mantenimiento "{maint.titulo}" marcado como realizado.')
    return redirect('mantenimiento_lista')


def mantenimiento_eliminar(request, pk):
    from .models import Mantenimiento, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    maint = get_object_or_404(Mantenimiento, pk=pk, user=user)
    if request.method == 'POST':
        titulo = maint.titulo
        maint.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Mantenimiento',
            entidad_id=pk,
            entidad_nombre=titulo,
            accion='Eliminación',
            detalles=f'Mantenimiento {titulo} eliminado.'
        )
        messages.success(request, f'Mantenimiento "{titulo}" eliminado.')
    return redirect('mantenimiento_lista')


def descargar_script_mantenimiento(request):
    import os
    from django.conf import settings
    from django.http import HttpResponse

    user = _get_user(request)
    if not user:
        return redirect('login')
        
    script_path = os.path.join(settings.BASE_DIR, 'assets', 'scripts', 'optimizar_windows.bat')
    if os.path.exists(script_path):
        with open(script_path, 'r', encoding='utf-8') as f:
            script_content = f.read()
            
        base_url = request.build_absolute_uri('/')
        if not base_url.endswith('/'):
            base_url += '/'
        if base_url.startswith('http://') and 'localhost' not in base_url and '127.0.0.1' not in base_url:
            base_url = base_url.replace('http://', 'https://', 1)
            
        empresa_id = request.session.get('empresa_activa_id', '')
        almacenes_lista = []
        if empresa_id:
            from .models import Almacen
            almacenes = Almacen.objects.filter(empresa_id=empresa_id)
            for a in almacenes:
                almacenes_lista.append({"id": a.id, "nombre": f"{a.nombre} ({a.get_tipo_display()})"})
            
        script_content = script_content.replace('{{BASE_URL}}', base_url)
        script_content = script_content.replace('{{USER_ID}}', str(user.id))
        script_content = script_content.replace('{{USER_EMPRESA}}', str(empresa_id))
        import json
        script_content = script_content.replace('{{ALMACENES_LISTA}}', json.dumps(almacenes_lista))
        
        response = HttpResponse(script_content, content_type='application/x-msdos-program')
        response['Content-Disposition'] = 'attachment; filename="optimizar_windows.bat"'
        return response
    messages.error(request, 'El script de mantenimiento no está disponible.')
    return redirect('mantenimiento_lista')

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.hashers import check_password

@csrf_exempt
def api_registrar_mantenimiento(request):
    import json
    from .models import User, Mantenimiento, Equipo, Empresa, CategoriaEquipo
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            pin = data.get('pin')
            user_id = data.get('user_id')
            empresa_id = data.get('empresa')
            notas = data.get('notas')
            
            user = User.objects.filter(id=user_id).first()
            if not user:
                return JsonResponse({'status': 'error', 'message': 'Usuario no encontrado.'}, status=404)
            
            if not user.pin_seguridad or not check_password(pin, user.pin_seguridad):
                return JsonResponse({'status': 'error', 'message': 'PIN incorrecto.'}, status=403)
            
            empresa_obj = None
            if empresa_id:
                empresa_obj = Empresa.objects.filter(id=empresa_id).first()
            if not empresa_obj:
                empresa_obj = Empresa.objects.filter(user__email_empresa=user.email_empresa).first()
                
            # Extraer datos de equipo del payload
            ip_local = data.get('ip_local', '')
            anydesk_id = data.get('anydesk_id', '')
            nombre_equipo = data.get('nombre_equipo', 'PC Desconocida')
            marca = data.get('marca', '')
            modelo = data.get('modelo', '')
            numero_serie = data.get('numero_serie', '')
            procesador = data.get('procesador', '')
            ram = data.get('ram', '')
            disco = data.get('disco', '')
            almacen_id = data.get('almacen_id')
            asignado_a = data.get('asignado_a', '')
            departamento = data.get('departamento', '')
            
            equipo = None
            if ip_local and empresa_obj:
                equipo = Equipo.objects.filter(ip=ip_local, empresa=empresa_obj).first()
            if not equipo and anydesk_id and empresa_obj:
                equipo = Equipo.objects.filter(numero_remoto=anydesk_id, empresa=empresa_obj).first()
                
            if not equipo:
                cat_pc = CategoriaEquipo.objects.filter(nombre__icontains='PC').first()
                if not cat_pc:
                    cat_pc = CategoriaEquipo.objects.create(nombre='PC / Computadora', descripcion='Generado automáticamente')
                
                from .models import Almacen
                almacen_obj = None
                if almacen_id:
                    almacen_obj = Almacen.objects.filter(id=almacen_id).first()
                if not almacen_obj and empresa_obj:
                    almacen_obj = Almacen.objects.filter(empresa=empresa_obj).first()
                
                equipo = Equipo.objects.create(
                    user=user,
                    empresa=empresa_obj,
                    nombre=nombre_equipo,
                    marca=marca,
                    modelo=modelo,
                    numero_serie=numero_serie,
                    asignado_a=asignado_a,
                    departamento=departamento,
                    procesador=procesador,
                    ram=ram,
                    disco=disco,
                    ip=ip_local,
                    numero_remoto=anydesk_id,
                    categoria=cat_pc,
                    almacen=almacen_obj,
                    estado='disponible',
                )
                
            equipo.fecha_ultimo_mantenimiento = timezone.now().date()
            equipo.save()
                
            Mantenimiento.objects.create(
                user=user,
                empresa=empresa_obj,
                titulo=f"Mantenimiento Automatizado - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
                tipo='Preventivo',
                estado='Realizado',
                responsable=user.nombre,
                equipo=equipo,
                notas=notas,
                fecha_registro=timezone.now()
            )
            return JsonResponse({'status': 'success', 'message': 'Mantenimiento registrado con éxito.'})
            
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Método no permitido.'}, status=405)


# ─── Servidores e Infraestructura ──────────────────────────────────────────────

def servidores_lista(request):
    from .models import Servidor, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    servidores = apply_empresa_filter(request, Servidor.objects.filter(user__email_empresa=user.email_empresa)).select_related('empresa')
    busqueda = request.GET.get('q', '').strip()
    estado_filtro = request.GET.get('estado', '')

    if busqueda:
        servidores = servidores.filter(
            Q(nombre__icontains=busqueda) |
            Q(ip__icontains=busqueda) |
            Q(rol__icontains=busqueda) |
            Q(sistema_operativo__icontains=busqueda)
        )
    if estado_filtro:
        servidores = servidores.filter(estado=estado_filtro)

    todos = apply_empresa_filter(request, Servidor.objects.filter(user__email_empresa=user.email_empresa))
    kpis = {
        'total': todos.count(),
        'activos': todos.filter(estado='Activo').count(),
        'mantenimiento': todos.filter(estado='Mantenimiento').count(),
        'baja': todos.filter(estado='Baja').count(),
    }

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa))

    return render(request, 'servidores.html', {
        'user': user,
        'servidores': servidores,
        'empresas': empresas,
        'busqueda': busqueda,
        'estado_filtro': estado_filtro,
        'estados': Servidor.ESTADO_CHOICES,
        'kpis': kpis,
    })


def servidor_nuevo(request):
    from .models import Servidor, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            srv = Servidor.objects.create(
                user=user,
                nombre=request.POST.get('nombre', '').strip(),
                ip=request.POST.get('ip', '').strip(),
                sistema_operativo=request.POST.get('sistema_operativo', '').strip(),
                rol=request.POST.get('rol', '').strip(),
                cpu=request.POST.get('cpu', '').strip(),
                ram=request.POST.get('ram', '').strip(),
                disco=request.POST.get('disco', '').strip(),
                ubicacion=request.POST.get('ubicacion', '').strip(),
                empresa=apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None,
                estado=request.POST.get('estado', 'Activo'),
                notas=request.POST.get('notas', '').strip(),
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Servidor',
                entidad_id=srv.id,
                entidad_nombre=srv.nombre,
                accion='Creación',
                detalles=f'Servidor {srv.nombre} ({srv.ip}) creado.'
            )
            messages.success(request, f'Servidor "{srv.nombre}" registrado.')
        except Exception as e:
            messages.error(request, f'Error al registrar servidor: {e}')
    return redirect('servidores_lista')


def servidor_editar(request, pk):
    from .models import Servidor, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    srv = get_object_or_404(Servidor, pk=pk, user=user)
    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            srv.nombre = request.POST.get('nombre', '').strip()
            srv.ip = request.POST.get('ip', '').strip()
            srv.sistema_operativo = request.POST.get('sistema_operativo', '').strip()
            srv.rol = request.POST.get('rol', '').strip()
            srv.cpu = request.POST.get('cpu', '').strip()
            srv.ram = request.POST.get('ram', '').strip()
            srv.disco = request.POST.get('disco', '').strip()
            srv.ubicacion = request.POST.get('ubicacion', '').strip()
            srv.empresa = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None
            srv.estado = request.POST.get('estado', 'Activo')
            srv.notas = request.POST.get('notas', '').strip()
            srv.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Servidor',
                entidad_id=srv.id,
                entidad_nombre=srv.nombre,
                accion='Edición',
                detalles=f'Servidor {srv.nombre} actualizado.'
            )
            messages.success(request, f'Servidor "{srv.nombre}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al editar servidor: {e}')
    return redirect('servidores_lista')


def servidor_eliminar(request, pk):
    from .models import Servidor, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    srv = get_object_or_404(Servidor, pk=pk, user=user)
    if request.method == 'POST':
        nombre = srv.nombre
        srv.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Servidor',
            entidad_id=pk,
            entidad_nombre=nombre,
            accion='Eliminación',
            detalles=f'Servidor {nombre} eliminado.'
        )
        messages.success(request, f'Servidor "{nombre}" eliminado.')
    return redirect('servidores_lista')


# ─── Backups y Copias de Seguridad ─────────────────────────────────────────────

def backups_lista(request):
    from .models import Backup, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    backups = apply_empresa_filter(request, Backup.objects.filter(user__email_empresa=user.email_empresa))
    busqueda = request.GET.get('q', '').strip()
    estado_filtro = request.GET.get('estado', '')

    if busqueda:
        backups = backups.filter(
            Q(nombre__icontains=busqueda) |
            Q(ubicacion_destino__icontains=busqueda) |
            Q(responsable__icontains=busqueda)
        )
    if estado_filtro:
        backups = backups.filter(estado=estado_filtro)

    todos = apply_empresa_filter(request, Backup.objects.filter(user__email_empresa=user.email_empresa))
    kpis = {
        'total': todos.count(),
        'ok': todos.filter(estado='OK').count(),
        'atrasados': todos.filter(estado='Atrasado').count(),
        'fallados': todos.filter(estado='Falló').count(),
    }

    return render(request, 'backups.html', {
        'user': user,
        'backups': backups,
        'busqueda': busqueda,
        'estado_filtro': estado_filtro,
        'estados': Backup.ESTADO_CHOICES,
        'tipos': Backup.TIPO_CHOICES,
        'frecuencias': Backup.FRECUENCIA_CHOICES,
        'kpis': kpis,
    })


def backup_nuevo(request):
    from .models import Backup, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            bk = Backup.objects.create(
                user=user,
                nombre=request.POST.get('nombre', '').strip(),
                tipo_backup=request.POST.get('tipo_backup', 'Completo'),
                frecuencia=request.POST.get('frecuencia', 'Diario'),
                ultima_ejecucion=request.POST.get('ultima_ejecucion') or None,
                proxima_ejecucion=request.POST.get('proxima_ejecucion') or None,
                ubicacion_destino=request.POST.get('ubicacion_destino', '').strip(),
                responsable=request.POST.get('responsable', '').strip(),
                estado=request.POST.get('estado', 'OK'),
                notas=request.POST.get('notas', '').strip(),
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Backup',
                entidad_id=bk.id,
                entidad_nombre=bk.nombre,
                accion='Creación',
                detalles=f'Tarea de backup {bk.nombre} configurada.'
            )
            messages.success(request, f'Tarea de copia de seguridad "{bk.nombre}" registrada.')
        except Exception as e:
            messages.error(request, f'Error al registrar backup: {e}')
    return redirect('backups_lista')


def backup_editar(request, pk):
    from .models import Backup, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    bk = get_object_or_404(Backup, pk=pk, user=user)
    if request.method == 'POST':
        try:
            bk.nombre = request.POST.get('nombre', '').strip()
            bk.tipo_backup = request.POST.get('tipo_backup', 'Completo')
            bk.frecuencia = request.POST.get('frecuencia', 'Diario')
            bk.ultima_ejecucion = request.POST.get('ultima_ejecucion') or None
            bk.proxima_ejecucion = request.POST.get('proxima_ejecucion') or None
            bk.ubicacion_destino = request.POST.get('ubicacion_destino', '').strip()
            bk.responsable = request.POST.get('responsable', '').strip()
            bk.estado = request.POST.get('estado', 'OK')
            bk.notas = request.POST.get('notas', '').strip()
            bk.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Backup',
                entidad_id=bk.id,
                entidad_nombre=bk.nombre,
                accion='Edición',
                detalles=f'Backup {bk.nombre} actualizado.'
            )
            messages.success(request, f'Backup "{bk.nombre}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al editar backup: {e}')
    return redirect('backups_lista')


def backup_eliminar(request, pk):
    from .models import Backup, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    bk = get_object_or_404(Backup, pk=pk, user=user)
    if request.method == 'POST':
        nombre = bk.nombre
        bk.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Backup',
            entidad_id=pk,
            entidad_nombre=nombre,
            accion='Eliminación',
            detalles=f'Backup {nombre} eliminado.'
        )
        messages.success(request, f'Backup "{nombre}" eliminado.')
    return redirect('backups_lista')


# ─── Documentación Técnica & Redes ─────────────────────────────────────────────

def netdocs_lista(request):
    from .models import DocumentacionRed, EnlaceRed, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    nodos = apply_empresa_filter(request, DocumentacionRed.objects.filter(user__email_empresa=user.email_empresa)).select_related('equipo__empresa')
    enlaces = apply_empresa_filter(request, EnlaceRed.objects.filter(user__email_empresa=user.email_empresa)).select_related('origen__equipo', 'destino__equipo')

    busqueda = request.GET.get('q', '').strip()
    tipo_filtro = request.GET.get('tipo', '')

    if busqueda:
        nodos = nodos.filter(
            Q(equipo__nombre__icontains=busqueda) |
            Q(equipo__ip__icontains=busqueda) |
            Q(vlan__icontains=busqueda) |
            Q(equipo__ubicacion__icontains=busqueda)
        )
    if tipo_filtro:
        nodos = nodos.filter(tipo_dispositivo=tipo_filtro)

    todos = apply_empresa_filter(request, DocumentacionRed.objects.filter(user__email_empresa=user.email_empresa))
    kpis = {
        'total_nodos': todos.count(),
        'switches': todos.filter(tipo_dispositivo='Switch').count(),
        'routers': todos.filter(tipo_dispositivo='Router').count(),
        'enlaces': enlaces.count(),
    }

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa))

    return render(request, 'netdocs.html', {
        'user': user,
        'nodos': nodos,
        'enlaces': enlaces,
        'empresas': empresas,
        'busqueda': busqueda,
        'tipo_filtro': tipo_filtro,
        'tipos': DocumentacionRed.TIPO_CHOICES,
        'kpis': kpis,
    })


def netdoc_nuevo(request):
    from .models import DocumentacionRed, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            from .models import Equipo, CategoriaEquipo
            emp_id = request.POST.get('empresa')
            empresa = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None
            
            # Crear Equipo primero
            cat_redes, _ = CategoriaEquipo.objects.get_or_create(nombre='Redes & Networking')
            equipo = Equipo.objects.create(
                user=user,
                empresa=empresa,
                nombre=request.POST.get('nombre', '').strip(),
                ip=request.POST.get('ip_address', '').strip(),
                ubicacion=request.POST.get('ubicacion', '').strip(),
                observaciones=request.POST.get('notas', '').strip(),
                categoria=cat_redes,
                estado='disponible'
            )

            nodo = DocumentacionRed.objects.create(
                user=user,
                equipo=equipo,
                tipo_dispositivo=request.POST.get('tipo_dispositivo', 'Switch'),
                vlan=request.POST.get('vlan', '').strip(),
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Redes',
                entidad_id=nodo.id,
                entidad_nombre=equipo.nombre,
                accion='Creación',
                detalles=f'Nodo de red {equipo.nombre} ({nodo.tipo_dispositivo}) agregado.'
            )
            messages.success(request, f'Dispositivo de red "{equipo.nombre}" registrado.')
        except Exception as e:
            messages.error(request, f'Error al registrar nodo de red: {e}')
    return redirect('netdocs_lista')


def netdoc_editar(request, pk):
    from .models import DocumentacionRed, Empresa, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    nodo = get_object_or_404(DocumentacionRed, pk=pk, user__email_empresa=user.email_empresa)
    if request.method == 'POST':
        try:
            emp_id = request.POST.get('empresa')
            empresa = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None
            
            # Update Equipo
            if nodo.equipo:
                nodo.equipo.nombre = request.POST.get('nombre', '').strip()
                nodo.equipo.ip = request.POST.get('ip_address', '').strip()
                nodo.equipo.ubicacion = request.POST.get('ubicacion', '').strip()
                nodo.equipo.empresa = empresa
                nodo.equipo.observaciones = request.POST.get('notas', '').strip()
                nodo.equipo.save()

            # Update DocumentacionRed
            nodo.tipo_dispositivo = request.POST.get('tipo_dispositivo', 'Switch')
            nodo.vlan = request.POST.get('vlan', '').strip()
            nodo.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Redes',
                entidad_id=nodo.id,
                entidad_nombre=nodo.equipo.nombre,
                accion='Edición',
                detalles=f'Nodo de red {nodo.equipo.nombre} actualizado.'
            )
            messages.success(request, f'Nodo de red "{nodo.equipo.nombre}" actualizado.')
        except Exception as e:
            messages.error(request, f'Error al editar nodo: {e}')
    return redirect('netdocs_lista')


def netdoc_eliminar(request, pk):
    from .models import DocumentacionRed, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    nodo = get_object_or_404(DocumentacionRed, pk=pk, user__email_empresa=user.email_empresa)
    if request.method == 'POST':
        nombre = nodo.equipo.nombre
        nodo.equipo.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Redes',
            entidad_id=pk,
            entidad_nombre=nombre,
            accion='Eliminación',
            detalles=f'Nodo de red {nombre} eliminado.'
        )
        messages.success(request, f'Nodo de red "{nombre}" eliminado.')
    return redirect('netdocs_lista')


def netdoc_link_nuevo(request):
    from .models import EnlaceRed, DocumentacionRed

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            origen_id = request.POST.get('origen')
            destino_id = request.POST.get('destino')
            etiqueta = request.POST.get('etiqueta', '').strip()
            if origen_id and destino_id and origen_id != destino_id:
                origen = get_object_or_404(DocumentacionRed, pk=origen_id, user__email_empresa=user.email_empresa)
                destino = get_object_or_404(DocumentacionRed, pk=destino_id, user__email_empresa=user.email_empresa)
                EnlaceRed.objects.create(
                    user=user,
                    origen=origen,
                    destino=destino,
                    etiqueta=etiqueta
                )
                messages.success(request, f'Enlace entre "{origen.nombre}" y "{destino.nombre}" creado.')
            else:
                messages.error(request, 'Seleccione dos nodos distintos.')
        except Exception as e:
            messages.error(request, f'Error al crear enlace: {e}')
    return redirect('netdocs_lista')


def netdoc_link_eliminar(request, pk):
    from .models import EnlaceRed

    user = _get_user(request)
    if not user:
        return redirect('login')

    enlace = get_object_or_404(EnlaceRed, pk=pk, user__email_empresa=user.email_empresa)
    if request.method == 'POST':
        enlace.delete()
        messages.success(request, 'Enlace de red eliminado.')
    return redirect('netdocs_lista')


from django.http import JsonResponse
import json
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def netdoc_api_enlace_crear(request):
    from .models import EnlaceRed, DocumentacionRed

    user = _get_user(request)
    if not user:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            origen_id = data.get('origen')
            destino_id = data.get('destino')
            etiqueta = data.get('etiqueta', '').strip()
            
            if origen_id and destino_id and origen_id != destino_id:
                origen = get_object_or_404(DocumentacionRed, pk=origen_id, user__email_empresa=user.email_empresa)
                destino = get_object_or_404(DocumentacionRed, pk=destino_id, user__email_empresa=user.email_empresa)
                
                # Check if it already exists
                if EnlaceRed.objects.filter(user__email_empresa=user.email_empresa, origen=origen, destino=destino).exists():
                    return JsonResponse({'error': 'El enlace ya existe.'}, status=400)
                
                enlace = EnlaceRed.objects.create(
                    user=user,
                    origen=origen,
                    destino=destino,
                    etiqueta=etiqueta
                )
                return JsonResponse({
                    'success': True,
                    'id': enlace.id,
                    'origen_id': origen.id,
                    'destino_id': destino.id,
                    'etiqueta': etiqueta
                })
            else:
                return JsonResponse({'error': 'Nodos inválidos.'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid method'}, status=405)

@csrf_exempt
def netdoc_api_enlace_eliminar(request, pk):
    from .models import EnlaceRed
    user = _get_user(request)
    if not user:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
        
    if request.method == 'POST':
        try:
            enlace = get_object_or_404(EnlaceRed, pk=pk, user__email_empresa=user.email_empresa)
            enlace.delete()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid method'}, status=405)




# ─── Mesa de Ayuda / Tickets ───────────────────────────────────────────────────

def tickets_lista(request):
    from .models import Ticket, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    tickets = apply_empresa_filter(request, Ticket.objects.filter(user__email_empresa=user.email_empresa))
    busqueda = request.GET.get('q', '').strip()
    estado_filtro = request.GET.get('estado', '')
    prioridad_filtro = request.GET.get('prioridad', '')

    if busqueda:
        tickets = tickets.filter(
            Q(titulo__icontains=busqueda) |
            Q(solicitante__icontains=busqueda) |
            Q(asignado_a__icontains=busqueda)
        )
    if estado_filtro:
        tickets = tickets.filter(estado=estado_filtro)
    if prioridad_filtro:
        tickets = tickets.filter(prioridad=prioridad_filtro)

    todos = apply_empresa_filter(request, Ticket.objects.filter(user__email_empresa=user.email_empresa))
    kpis = {
        'total': todos.count(),
        'abiertos': todos.filter(estado='Abierto').count(),
        'en_progreso': todos.filter(estado='En progreso').count(),
        'resueltos': todos.filter(estado__in=['Resuelto', 'Cerrado']).count(),
    }

    return render(request, 'tickets.html', {
        'user': user,
        'tickets': tickets,
        'busqueda': busqueda,
        'estado_filtro': estado_filtro,
        'prioridad_filtro': prioridad_filtro,
        'estados': Ticket.ESTADO_CHOICES,
        'prioridades': Ticket.PRIORIDAD_CHOICES,
        'categorias': Ticket.CATEGORIA_CHOICES,
        'kpis': kpis,
    })


def ticket_nuevo(request):
    from .models import Ticket, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            t = Ticket.objects.create(
                user=user,
                titulo=request.POST.get('titulo', '').strip(),
                descripcion=request.POST.get('descripcion', '').strip(),
                categoria=request.POST.get('categoria', 'Hardware'),
                prioridad=request.POST.get('prioridad', 'Media'),
                estado='Abierto',
                solicitante=request.POST.get('solicitante', '').strip(),
                asignado_a=request.POST.get('asignado_a', '').strip(),
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Ticket',
                entidad_id=t.id,
                entidad_nombre=t.titulo,
                accion='Creación',
                detalles=f'Ticket #{t.id} ({t.titulo}) abierto por {t.solicitante or "usuario"}.'
            )
            messages.success(request, f'Ticket #{t.id} creado con éxito.')
            return redirect('ticket_detalle', pk=t.pk)
        except Exception as e:
            messages.error(request, f'Error al crear ticket: {e}')
    return redirect('tickets_lista')


def ticket_detalle(request, pk):
    from .models import Ticket, TicketActualizacion

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    ticket = get_object_or_404(Ticket, pk=pk, user=user)

    if request.method == 'POST':
        nota = request.POST.get('nota', '').strip()
        nuevo_estado = request.POST.get('estado', '')
        if nota or nuevo_estado:
            if nuevo_estado and nuevo_estado != ticket.estado:
                ticket.estado = nuevo_estado
                ticket.save()
            TicketActualizacion.objects.create(
                ticket=ticket,
                user=user,
                nota=nota or f'Estado cambiado a {nuevo_estado}',
                estado_nuevo=nuevo_estado
            )
            messages.success(request, 'Actualización agregada al ticket.')
            return redirect('ticket_detalle', pk=pk)

    actualizaciones = ticket.actualizaciones.all().select_related('user')

    return render(request, 'ticket_detalle.html', {
        'user': user,
        'ticket': ticket,
        'actualizaciones': actualizaciones,
        'estados': Ticket.ESTADO_CHOICES,
    })


def ticket_eliminar(request, pk):
    from .models import Ticket, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    ticket = get_object_or_404(Ticket, pk=pk, user=user)
    if request.method == 'POST':
        titulo = ticket.titulo
        ticket.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Ticket',
            entidad_id=pk,
            entidad_nombre=titulo,
            accion='Eliminación',
            detalles=f'Ticket #{pk} ({titulo}) eliminado.'
        )
        messages.success(request, f'Ticket #{pk} eliminado.')
    return redirect('tickets_lista')


# ─── Base de Conocimiento (KB) ────────────────────────────────────────────────

def kb_lista(request):
    from .models import ArticuloKB, HistorialMovimiento

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    articulos = apply_empresa_filter(request, ArticuloKB.objects.filter(user__email_empresa=user.email_empresa))
    busqueda = request.GET.get('q', '').strip()
    cat_filtro = request.GET.get('categoria', '')

    if busqueda:
        articulos = articulos.filter(
            Q(titulo__icontains=busqueda) |
            Q(contenido__icontains=busqueda) |
            Q(categoria__icontains=busqueda)
        )
    if cat_filtro:
        articulos = articulos.filter(categoria=cat_filtro)

    categorias = apply_empresa_filter(request, ArticuloKB.objects.filter(user__email_empresa=user.email_empresa)).values_list('categoria', flat=True).distinct()

    return render(request, 'kb.html', {
        'user': user,
        'articulos': articulos,
        'busqueda': busqueda,
        'cat_filtro': cat_filtro,
        'categorias': [c for c in categorias if c],
    })


def kb_nuevo(request):
    from .models import ArticuloKB, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            art = ArticuloKB.objects.create(
                user=user,
                titulo=request.POST.get('titulo', '').strip(),
                categoria=request.POST.get('categoria', '').strip(),
                contenido=request.POST.get('contenido', '').strip(),
                autor=user.nombre,
            )
            HistorialMovimiento.objects.create(
                user=user,
                modulo='Base de Conocimiento',
                entidad_id=art.id,
                entidad_nombre=art.titulo,
                accion='Creación',
                detalles=f'Artículo "{art.titulo}" publicado.'
            )
            messages.success(request, f'Artículo "{art.titulo}" publicado.')
            return redirect('kb_detalle', pk=art.pk)
        except Exception as e:
            messages.error(request, f'Error al publicar artículo: {e}')
    return redirect('kb_lista')


def kb_detalle(request, pk):
    from .models import ArticuloKB

    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    articulo = get_object_or_404(ArticuloKB, pk=pk, user=user)

    return render(request, 'kb_detalle.html', {
        'user': user,
        'articulo': articulo,
    })


def kb_editar(request, pk):
    from .models import ArticuloKB, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    art = get_object_or_404(ArticuloKB, pk=pk, user=user)
    if request.method == 'POST':
        try:
            art.titulo = request.POST.get('titulo', '').strip()
            art.categoria = request.POST.get('categoria', '').strip()
            art.contenido = request.POST.get('contenido', '').strip()
            art.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Base de Conocimiento',
                entidad_id=art.id,
                entidad_nombre=art.titulo,
                accion='Edición',
                detalles=f'Artículo "{art.titulo}" editado.'
            )
            messages.success(request, f'Artículo "{art.titulo}" actualizado.')
            return redirect('kb_detalle', pk=art.pk)
        except Exception as e:
            messages.error(request, f'Error al editar artículo: {e}')
    return redirect('kb_lista')


def kb_eliminar(request, pk):
    from .models import ArticuloKB, HistorialMovimiento

    user = _get_user(request)
    if not user:
        return redirect('login')

    art = get_object_or_404(ArticuloKB, pk=pk, user=user)
    if request.method == 'POST':
        titulo = art.titulo
        art.delete()
        HistorialMovimiento.objects.create(
            user=user,
            modulo='Base de Conocimiento',
            entidad_id=pk,
            entidad_nombre=titulo,
            accion='Eliminación',
            detalles=f'Artículo "{titulo}" eliminado.'
        )
        messages.success(request, f'Artículo "{titulo}" eliminado.')
    return redirect('kb_lista')


# ─── Gestión de Empleados ─────────────────────────────────────────────────────

def empleados_lista(request):
    user = _get_user(request)
    if not user:
        return redirect('login')

    if user.rol != 'admin':
        messages.error(request, 'Solo los administradores pueden gestionar empleados.')
        return redirect('dashboard')

    # Filtrar usuarios de la misma empresa
    empleados = list(User.objects.filter(email_empresa=user.email_empresa).exclude(id=user.id).order_by('-fecha_registro'))
    for emp in empleados:
        emp.permisos_json = json.dumps({p.modulo: p.nivel for p in emp.permisos.all()})
    
    return render(request, 'empleados.html', {
        'user': user,
        'empleados': empleados,
        'modulos': ModuloChoices.choices,
        'niveles': NivelAcceso.choices,
    })


def empleado_nuevo(request):
    user = _get_user(request)
    if not user or user.rol != 'admin':
        return redirect('dashboard')

    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        password = request.POST.get('password', '')

        if not nombre or not password:
            messages.error(request, 'El nombre y la contraseña son obligatorios.')
            return redirect('empleados_lista')

        if User.objects.filter(email_empresa=user.email_empresa, nombre__iexact=nombre).exists():
            messages.error(request, 'Ya existe un empleado con ese nombre.')
            return redirect('empleados_lista')

        try:
            nuevo_emp = User.objects.create(
                email_empresa=user.email_empresa,
                nombre=nombre,
                telefono=telefono,
                password=make_password(password),
                rol='editor' # Rol base, los permisos mandan
            )
            pin_seguridad = request.POST.get('pin_seguridad', '')
            if pin_seguridad:
                nuevo_emp.pin_seguridad = make_password(pin_seguridad)
                nuevo_emp.save(update_fields=['pin_seguridad'])

            # Asignar permisos
            for modulo_code, _ in ModuloChoices.choices:
                nivel_str = request.POST.get(f'permiso_{modulo_code}')
                if nivel_str:
                    nivel = int(nivel_str)
                    if nivel > NivelAcceso.NONE:
                        PermisoUsuario.objects.create(user=nuevo_emp, modulo=modulo_code, nivel=nivel)

            messages.success(request, f'Empleado {nombre} creado con éxito.')
        except Exception as e:
            messages.error(request, f'Error al crear empleado: {e}')

    return redirect('empleados_lista')


def empleado_editar(request, pk):
    user = _get_user(request)
    if not user or user.rol != 'admin':
        return redirect('dashboard')

    empleado = get_object_or_404(User, pk=pk, email_empresa=user.email_empresa)

    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        password = request.POST.get('password', '')

        if not nombre:
            messages.error(request, 'El nombre es obligatorio.')
            return redirect('empleados_lista')

        if User.objects.filter(email_empresa=user.email_empresa, nombre__iexact=nombre).exclude(id=pk).exists():
            messages.error(request, 'Ya existe otro empleado con ese nombre.')
            return redirect('empleados_lista')

        try:
            empleado.nombre = nombre
            empleado.telefono = telefono
            if password:
                empleado.password = make_password(password)
            pin_seguridad = request.POST.get('pin_seguridad', '')
            if pin_seguridad:
                empleado.pin_seguridad = make_password(pin_seguridad)
            elif 'pin_seguridad' in request.POST and not pin_seguridad:
                empleado.pin_seguridad = None
            empleado.save()

            # Actualizar permisos
            for modulo_code, _ in ModuloChoices.choices:
                nivel_str = request.POST.get(f'permiso_{modulo_code}')
                if nivel_str:
                    nivel = int(nivel_str)
                    if nivel > NivelAcceso.NONE:
                        PermisoUsuario.objects.update_or_create(
                            user=empleado, modulo=modulo_code,
                            defaults={'nivel': nivel}
                        )
                    else:
                        PermisoUsuario.objects.filter(user=empleado, modulo=modulo_code).delete()

            messages.success(request, f'Empleado {nombre} actualizado.')
        except Exception as e:
            messages.error(request, f'Error al actualizar empleado: {e}')

    return redirect('empleados_lista')


def empleado_eliminar(request, pk):
    user = _get_user(request)
    if not user or user.rol != 'admin':
        return redirect('dashboard')

    empleado = get_object_or_404(User, pk=pk, email_empresa=user.email_empresa)
    if request.method == 'POST':
        nombre = empleado.nombre
        empleado.delete()
        messages.success(request, f'Empleado {nombre} eliminado correctamente.')
    return redirect('empleados_lista')



# ─── Visitas Técnicas ─────────────────────────────────────────────────────────

@requiere_permiso('visitas', NivelAcceso.VIEW)
def visitas_lista(request):
    from .models import Visita, Empresa, Almacen

    user = _get_user(request)
    if not user:
        return redirect('login')

    visitas_qs = Visita.objects.select_related('empresa', 'almacen').filter(user__email_empresa=user.email_empresa)
    visitas = apply_empresa_filter(request, visitas_qs).order_by('-fecha_visita')

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa))
    almacenes = apply_empresa_filter(request, Almacen.objects.filter(empresa__user__email_empresa=user.email_empresa))

    kpis = {
        'total': visitas.count(),
        'este_mes': visitas.filter(fecha_visita__month=timezone.now().month).count()
    }

    return render(request, 'visitas.html', {
        'user': user,
        'visitas': visitas,
        'empresas': empresas,
        'almacenes': almacenes,
        'kpis': kpis
    })

@requiere_permiso('visitas', NivelAcceso.MODIFY)
def visita_nueva(request):
    from .models import Visita, Empresa, Almacen

    user = _get_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        try:
            empresa_id = request.POST.get('empresa')
            almacen_id = request.POST.get('almacen')
            firma_base64 = request.POST.get('firma_atiende', '').strip()

            empresa = get_object_or_404(Empresa, id=empresa_id, user__email_empresa=user.email_empresa)
            almacen = Almacen.objects.get(id=almacen_id, empresa__user__email_empresa=user.email_empresa) if almacen_id else None

            empleado_responsable = request.POST.get('empleado_responsable')
            if not empleado_responsable or user.rol != 'admin':
                empleado_responsable = user.nombre

            Visita.objects.create(
                user=user,
                empresa=empresa,
                almacen=almacen,
                motivo=request.POST.get('motivo', '').strip(),
                actividades_realizadas=request.POST.get('actividades_realizadas', '').strip(),
                empleado_responsable=empleado_responsable,
                nombre_atiende=request.POST.get('nombre_atiende', '').strip(),
                firma_atiende=firma_base64
            )
            messages.success(request, 'Informe de visita registrado exitosamente.')
        except Exception as e:
            messages.error(request, f'Error al registrar la visita: {e}')
    
    return redirect('visitas_lista')

@requiere_permiso('visitas', NivelAcceso.VIEW)
def visita_detalle(request, pk):
    from .models import Visita

    user = _get_user(request)
    if not user:
        return redirect('login')

    visita = get_object_or_404(Visita, pk=pk, user__email_empresa=user.email_empresa)
    return render(request, 'visita_detalle.html', {'visita': visita, 'user': user})

@requiere_permiso('visitas', NivelAcceso.DELETE)
def visita_eliminar(request, pk):
    from .models import Visita

    user = _get_user(request)
    if not user:
        return redirect('login')

    visita = get_object_or_404(Visita, pk=pk, user__email_empresa=user.email_empresa)
    if request.method == 'POST':
        visita.delete()
        messages.success(request, 'Visita eliminada.')
    return redirect('visitas_lista')

def netdoc_api_guardar_posicion(request, pk):
    from .models import DocumentacionRed
    import json
    from django.http import JsonResponse
    user = _get_user(request)
    if not user:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    if request.method == 'POST':
        try:
            nodo = get_object_or_404(DocumentacionRed, pk=pk, user__email_empresa=user.email_empresa)
            data = json.loads(request.body)
            nodo.pos_x = data.get('x')
            nodo.pos_y = data.get('y')
            nodo.save(update_fields=['pos_x', 'pos_y'])
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid method'}, status=405)

def netdoc_api_guardar_posiciones_bulk(request):
    from .models import DocumentacionRed
    import json
    from django.http import JsonResponse
    user = _get_user(request)
    if not user:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            # data should be { "positions": { "1": {"x": 100, "y": 200}, "2": ... } }
            positions = data.get('positions', {})
            for pk_str, pos in positions.items():
                try:
                    nodo = DocumentacionRed.objects.get(pk=int(pk_str), user__email_empresa=user.email_empresa)
                    nodo.pos_x = pos.get('x')
                    nodo.pos_y = pos.get('y')
                    nodo.save(update_fields=['pos_x', 'pos_y'])
                except DocumentacionRed.DoesNotExist:
                    continue
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid method'}, status=405)


# ─── Perfiles y Credenciales ───────────────────────────────────────────────────

from cryptography.fernet import Fernet
from django.conf import settings

def get_fernet():
    key = getattr(settings, 'FERNET_MASTER_KEY', None)
    if not key:
        raise Exception('FERNET_MASTER_KEY no configurado en settings.py')
    return Fernet(key.encode('utf-8'))

def perfiles_lista(request):
    user = _get_user(request)
    if not user:
        messages.error(request, 'Debe iniciar sesión para acceder al panel.')
        return redirect('login')

    if request.method == 'POST':
        nombre_perfil = request.POST.get('nombre_perfil', '').strip()
        notas_perfil = request.POST.get('notas_perfil', '').strip()
        passwords = request.POST.getlist('password[]')

        if not nombre_perfil or not passwords or not any(passwords):
            messages.error(request, 'El nombre del perfil y al menos una contraseña son obligatorios.')
        else:
            try:
                from .models import Perfil, Credencial, Empresa
                f = get_fernet()
                
                empresa_id = request.POST.get('empresa') or request.session.get('empresa_activa_id')
                if empresa_id:
                    empresa = Empresa.objects.filter(id=empresa_id, user__email_empresa=user.email_empresa).first()
                else:
                    empresa = None
                
                perfil = Perfil.objects.create(
                    user=user,
                    empresa=empresa,
                    nombre_perfil=nombre_perfil,
                    notas=notas_perfil
                )
                
                tipos = request.POST.getlist('tipo_credencial[]')
                usuarios = request.POST.getlist('usuario_credencial[]')
                passwords = request.POST.getlist('password[]')
                
                for i in range(len(usuarios)):
                    if not usuarios[i] or not passwords[i]:
                        continue
                    
                    encrypted_password = f.encrypt(passwords[i].encode('utf-8')).decode('utf-8')
                    Credencial.objects.create(
                        perfil=perfil,
                        tipo_credencial=tipos[i] if i < len(tipos) else '',
                        usuario_credencial=usuarios[i],
                        password_encriptada=encrypted_password
                    )
                messages.success(request, 'Perfil y credenciales guardados correctamente.')
            except Exception as e:
                messages.error(request, f'Error al crear el perfil: {e}')
        return redirect('perfiles_lista')

    from .models import Perfil, Credencial, Empresa
    perfiles = Perfil.objects.filter(user__email_empresa=user.email_empresa)
    perfiles = apply_empresa_filter(request, perfiles)

    busqueda = request.GET.get('q', '')
    if busqueda:
        from django.db.models import Q
        perfiles = perfiles.filter(
            Q(nombre_perfil__icontains=busqueda) | 
            Q(credenciales__tipo_credencial__icontains=busqueda) |
            Q(credenciales__usuario_credencial__icontains=busqueda)
        ).distinct()

    empresas = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, activa=True)).order_by('nombre')
    
    empresa_activa_id = request.session.get('empresa_activa_id')
    if empresa_activa_id:
        try: empresa_activa_id = int(empresa_activa_id)
        except: empresa_activa_id = None

    return render(request, 'perfiles.html', {
        'perfiles': perfiles,
        'busqueda': busqueda,
        'empresas': empresas,
        'empresa_activa_id': empresa_activa_id,
        'user': user
    })

def perfil_editar(request, pk):
    user = _get_user(request)
    if not user:
        return redirect('login')
        
    if request.method == 'POST':
        from .models import Perfil, Credencial
        perfil = get_object_or_404(Perfil, pk=pk, user__email_empresa=user.email_empresa)
        
        empresa_activa_id = request.session.get('empresa_activa_id')
        if empresa_activa_id:
            if perfil.empresa_id and str(perfil.empresa_id) != str(empresa_activa_id):
                messages.error(request, 'No tiene permisos para editar este perfil.')
                return redirect('perfiles_lista')

        nombre_perfil = request.POST.get('nombre_perfil', '').strip()
        notas_perfil = request.POST.get('notas_perfil', '').strip()
        passwords = request.POST.getlist('password[]')

        if not nombre_perfil or not passwords or not any(passwords):
            messages.error(request, 'El nombre del perfil y al menos una contraseña son obligatorios.')
        else:
            try:
                empresa_id = request.POST.get('empresa') or request.session.get('empresa_activa_id')
                if empresa_id:
                    from .models import Empresa
                    empresa_obj = Empresa.objects.filter(id=empresa_id, user__email_empresa=user.email_empresa).first()
                    perfil.empresa = empresa_obj
                else:
                    perfil.empresa = None
                    
                perfil.nombre_perfil = nombre_perfil
                perfil.notas = notas_perfil
                perfil.save()
                
                # Delete old credentials
                perfil.credenciales.all().delete()
                
                # Create new credentials
                f = get_fernet()
                tipos = request.POST.getlist('tipo_credencial[]')
                usuarios = request.POST.getlist('usuario_credencial[]')
                
                for i in range(len(usuarios)):
                    if not usuarios[i] or not passwords[i]:
                        continue
                    
                    encrypted_password = f.encrypt(passwords[i].encode('utf-8')).decode('utf-8')
                    Credencial.objects.create(
                        perfil=perfil,
                        tipo_credencial=tipos[i] if i < len(tipos) else '',
                        usuario_credencial=usuarios[i],
                        password_encriptada=encrypted_password
                    )
                messages.success(request, 'Perfil actualizado correctamente.')
            except Exception as e:
                messages.error(request, f'Error al actualizar el perfil: {e}')
                
    return redirect('perfiles_lista')

def perfil_eliminar(request, pk):
    user = _get_user(request)
    if not user:
        return redirect('login')
    if request.method == 'POST':
        from .models import Perfil
        perfil = get_object_or_404(Perfil, pk=pk, user__email_empresa=user.email_empresa)
        empresa_activa_id = request.session.get('empresa_activa_id')
        if empresa_activa_id:
            if perfil.empresa_id and str(perfil.empresa_id) != str(empresa_activa_id):
                messages.error(request, 'No tiene permisos para eliminar este perfil.')
                return redirect('perfiles_lista')
        perfil.delete()
        messages.success(request, 'Perfil eliminado.')
    return redirect('perfiles_lista')

def perfiles_api_ver_perfil(request):
    import json
    from django.http import JsonResponse
    from django.contrib.auth.hashers import check_password
    
    user = _get_user(request)
    if not user:
        return JsonResponse({'error': 'No autenticado'}, status=401)
        
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
        
    try:
        data = json.loads(request.body)
        perfil_id = data.get('perfil_id')
        pin = data.get('pin', '')
        
        if not user.pin_seguridad:
            return JsonResponse({'error': 'No tienes un PIN configurado. Contacta al administrador.'}, status=403)
            
        if not check_password(pin, user.pin_seguridad):
            return JsonResponse({'error': 'PIN incorrecto.'}, status=403)
            
        from .models import Perfil
        perfil = get_object_or_404(Perfil, pk=perfil_id, user__email_empresa=user.email_empresa)
        
        f = get_fernet()
        credenciales_data = []
        for cred in perfil.credenciales.all():
            try:
                decrypted_password = f.decrypt(cred.password_encriptada.encode('utf-8')).decode('utf-8')
            except:
                decrypted_password = "Error al desencriptar"
            
            credenciales_data.append({
                'id': cred.id,
                'tipo': cred.tipo_credencial or '',
                'usuario': cred.usuario_credencial,
                'password': decrypted_password,
            })
        
        return JsonResponse({
            'success': True, 
            'credenciales': credenciales_data, 
            'empresa_id': perfil.empresa_id if perfil.empresa else ''
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
