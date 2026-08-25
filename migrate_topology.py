from app1.models import DocumentacionRed, Equipo, CategoriaEquipo

def migrate_topology():
    # Aseguramos que existe la categoría 'Redes & Networking' o la creamos
    categoria, _ = CategoriaEquipo.objects.get_or_create(nombre='Redes & Networking')

    for nodo in DocumentacionRed.objects.filter(equipo__isnull=True):
        print(f"Migrando nodo: {nodo.nombre}")
        equipo = Equipo.objects.create(
            user=nodo.user,
            empresa=nodo.empresa,
            nombre=nodo.nombre,
            ip=nodo.ip_address,
            ubicacion=nodo.ubicacion,
            observaciones=nodo.notas,
            categoria=categoria,
            estado='disponible'
        )
        nodo.equipo = equipo
        nodo.save()
    print("Migración completada.")

migrate_topology()
