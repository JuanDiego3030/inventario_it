import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "proyecto.settings")
django.setup()
from django.template import Context, Template
from app1.models import DocumentacionRed, User

user = User.objects.filter(email_empresa__isnull=False).first()
nodos = DocumentacionRed.objects.filter(user__email_empresa=user.email_empresa)

template = Template("""
    const rawNodes = [
      {% for n in nodos %}
      {
        id: {{ n.id }},
        x: "{{ n.pos_x }}",
        y: "{{ n.pos_y }}"
      }{% if not forloop.last %},{% endif %}
      {% endfor %}
    ];
""")
print(template.render(Context({'nodos': nodos})))
