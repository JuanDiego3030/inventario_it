import re

with open('app1/views.py', 'r') as f:
    content = f.read()

helper_code = """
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
    if model_name == 'Backup':
        return qs.filter(servidor__empresa_id=empresa_activa_id)
    if model_name == 'TicketActualizacion':
        return qs.filter(ticket__empresa_id=empresa_activa_id)
        
    return qs
"""

if "def apply_empresa_filter" not in content:
    content = content.replace("# ─── Helper y Filtro Global ───────────────────────────────────────────────────", "# ─── Helper y Filtro Global ───────────────────────────────────────────────────\n" + helper_code)

# To wrap queries, we will use a regex to find all `.filter(user__email_empresa=user.email_empresa)` 
# Wait, actually let's just find `.objects.filter(user__email_empresa=user.email_empresa` 
# and wrap it up to the closing parenthesis?
# Instead of complex AST manipulation, let's just use Python's ast module, or do it with regex carefully.

# Let's replace "Model.objects.filter(user__email_empresa=user.email_empresa)" 
# with "apply_empresa_filter(request, Model.objects.filter(user__email_empresa=user.email_empresa))"
# We only care about root `.objects` calls, not chained filters usually, because `.objects.filter(...)` is the main entry point.

# We can replace: `([^ ]+)\.objects\.all\(\)`
# with `apply_empresa_filter(request, \1.objects.all())`
content = re.sub(r'([A-Z][a-zA-Z0-9_]*)\.objects\.all\(\)', r'apply_empresa_filter(request, \1.objects.all())', content)

# We can replace: `([^ ]+)\.objects\.filter\((.*?)\)(?!\.)` where the lookahead avoids replacing things that are chained immediately, but actually even if it is chained like `.count()`, we can wrap it:
# `apply_empresa_filter(request, Equipo.objects.filter(...)).count()`

# A safer approach is to regex match `([A-Z][a-zA-Z0-9_]*)\.objects\.filter\([^)]*user__email_empresa=user\.email_empresa[^)]*\)`
# and wrap it.
pattern = r'([A-Z][a-zA-Z0-9_]*)\.objects\.filter\(([^)]*user__email_empresa=user\.email_empresa[^)]*)\)'
replacement = r'apply_empresa_filter(request, \1.objects.filter(\2))'
content = re.sub(pattern, replacement, content)

# What about `select_related('...').filter(...)`?
pattern2 = r'([A-Z][a-zA-Z0-9_]*)\.objects\.select_related\(([^)]*)\)\.filter\(([^)]*user__email_empresa=user\.email_empresa[^)]*)\)'
replacement2 = r'apply_empresa_filter(request, \1.objects.select_related(\2).filter(\3))'
content = re.sub(pattern2, replacement2, content)


with open('app1/views.py', 'w') as f:
    f.write(content)

print("Replaced!")
