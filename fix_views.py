import re

with open('app1/views.py', 'r') as f:
    content = f.read()

def replace_tenant(match):
    prefix = match.group(1)
    args = match.group(2)
    
    new_args = re.sub(r'(\b\w*?user)=user\b', r'\1__email_empresa=user.email_empresa', args)
    
    return prefix + new_args

content = re.sub(r'(\.(?:filter|get|exclude|update|annotate)\()([^)]+)', replace_tenant, content)

with open('app1/views.py', 'w') as f:
    f.write(content)

print("Done")
