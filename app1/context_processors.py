from .models import Empresa

def empresa_context(request):
    """
    Inyecta la lista de empresas del usuario y la empresa activa en el contexto global.
    """
    context = {
        'empresas_list': [],
        'empresa_activa_id': None,
        'empresa_activa': None,
    }

    user_email_empresa = request.session.get('user_email_empresa')
    if not user_email_empresa:
        return context

    # Añadir lista de empleados e información del usuario actual
    from .models import User
    empleados = User.objects.filter(email_empresa=user_email_empresa).order_by('nombre')
    context['empleados_list'] = empleados
    context['current_user_id'] = request.session.get('user_id')
    
    current_user_id = request.session.get('user_id')
    if current_user_id:
        current_user = next((u for u in empleados if u.id == current_user_id), None)
        if current_user:
            context['current_user_rol'] = current_user.rol
            context['current_user_name'] = current_user.nombre

    # Obtener todas las empresas de la organización
    empresas = Empresa.objects.filter(user__email_empresa=user_email_empresa, activa=True).order_by('nombre')
    context['empresas_list'] = empresas

    # Obtener la empresa activa de la sesión
    empresa_activa_id = request.session.get('empresa_activa_id')
    if empresa_activa_id:
        try:
            empresa_activa_id = int(empresa_activa_id)
            context['empresa_activa_id'] = empresa_activa_id
            empresa_obj = next((e for e in empresas if e.id == empresa_activa_id), None)
            context['empresa_activa'] = empresa_obj
        except ValueError:
            pass

    return context
