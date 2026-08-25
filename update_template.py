import re

with open('app1/templates/netdocs.html', 'r') as f:
    content = f.read()

replacements = {
    'n.nombre': 'n.equipo.nombre',
    'n.notas': 'n.equipo.observaciones',
    'n.ip_address': 'n.equipo.ip',
    'n.ubicacion': 'n.equipo.ubicacion',
    'n.empresa.nombre': 'n.equipo.empresa.nombre',
    'n.empresa.id': 'n.equipo.empresa.id',
    'n.empresa_id': 'n.equipo.empresa_id',
    '{% if n.empresa %}': '{% if n.equipo.empresa %}',
    'e.origen.nombre': 'e.origen.equipo.nombre',
    'e.destino.nombre': 'e.destino.equipo.nombre',
}

for old, new in replacements.items():
    content = content.replace(old, new)

with open('app1/templates/netdocs.html', 'w') as f:
    f.write(content)
