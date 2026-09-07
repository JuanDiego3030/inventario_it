from app1.models import User, Empresa, Equipo
print("Usuarios:")
for u in User.objects.all():
    print(f" - {u.id}: {u.email_empresa} (nombre: {u.nombre})")
print("\nEmpresas:")
for e in Empresa.objects.all():
    print(f" - {e.id}: {e.nombre} (email: {e.email}, user: {e.user_id})")
