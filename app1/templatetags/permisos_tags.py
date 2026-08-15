from django import template
from app1.models import PermisoUsuario

register = template.Library()

@register.simple_tag
def has_perm(user, modulo, nivel_req=1):
    if not user or getattr(user, 'is_anonymous', False):
        return False
    
    # Comprobar que sea nuestro modelo User y tenga ID válido
    if not hasattr(user, 'id') or user.id is None:
        return False

    if getattr(user, 'rol', '') == 'admin':
        return True
    try:
        perm = PermisoUsuario.objects.get(user=user, modulo=modulo)
        return perm.nivel >= int(nivel_req)
    except PermisoUsuario.DoesNotExist:
        return False
