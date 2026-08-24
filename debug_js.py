import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'App_Inventario.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

User = get_user_model()
# Get first user
user = User.objects.first()
client = Client()
client.force_login(user)

response = client.get('/inventario/redes/')
html = response.content.decode('utf-8')

# Find the script block for vis.js
import re
match = re.search(r'rawNodes\s*=\s*\[(.*?)\];', html, re.DOTALL)
if match:
    print("RAWNODES:")
    print(match.group(1))
else:
    print("rawNodes not found")
    
match_edges = re.search(r'rawEdges\s*=\s*\[(.*?)\];', html, re.DOTALL)
if match_edges:
    print("RAWEDGES:")
    print(match_edges.group(1))

