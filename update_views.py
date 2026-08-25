import re

with open('app1/views.py', 'r') as f:
    content = f.read()

# For netdoc_editar
target = """            emp_id = request.POST.get('empresa')
            nodo.nombre = request.POST.get('nombre', '').strip()
            nodo.tipo_dispositivo = request.POST.get('tipo_dispositivo', 'Switch')
            nodo.ip_address = request.POST.get('ip_address', '').strip()
            nodo.vlan = request.POST.get('vlan', '').strip()
            nodo.ubicacion = request.POST.get('ubicacion', '').strip()
            nodo.empresa = apply_empresa_filter(request, Empresa.objects.filter(user__email_empresa=user.email_empresa, id=emp_id)).first() if emp_id else None
            nodo.notas = request.POST.get('notas', '').strip()
            nodo.save()

            HistorialMovimiento.objects.create(
                user=user,
                modulo='Redes',
                entidad_id=nodo.id,
                entidad_nombre=nodo.nombre,
                accion='Edición',
                detalles=f'Nodo de red {nodo.nombre} actualizado.'
            )
            messages.success(request, f'Nodo de red "{nodo.nombre}" actualizado.')"""

replacement = """            emp_id = request.POST.get('empresa')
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
            messages.success(request, f'Nodo de red "{nodo.equipo.nombre}" actualizado.')"""

if target in content:
    content = content.replace(target, replacement)
    print("Replaced netdoc_editar")
else:
    print("Target not found!")

# For netdoc_eliminar
target2 = """        nombre = nodo.nombre"""
replacement2 = """        nombre = nodo.equipo.nombre"""
content = content.replace(target2, replacement2)

with open('app1/views.py', 'w') as f:
    f.write(content)
