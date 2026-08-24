from django.db import models
from django.utils import timezone


# ─── Usuarios (Clientes / TI) ────────────────────────────────────────────────
class User(models.Model):
    ROL_CHOICES = [
        ('admin', 'Administrador'),
        ('editor', 'Editor'),
        ('viewer', 'Solo Lectura'),
    ]

    nombre          = models.CharField(max_length=150)
    email_empresa   = models.EmailField(max_length=150, default='empresa@empresa.com', verbose_name='Correo de la Empresa')
    password        = models.CharField(max_length=128)
    email           = models.EmailField(max_length=150, blank=True, null=True)
    telefono        = models.CharField(max_length=20, blank=True, null=True)
    rol             = models.CharField(max_length=20, choices=ROL_CHOICES, default='admin')
    ultimo_login    = models.DateTimeField(null=True, blank=True, verbose_name='Último Inicio de Sesión')
    ultimo_login_ip = models.CharField(max_length=50, blank=True, null=True, verbose_name='IP del Último Login')
    bloqueado       = models.BooleanField(default=False)
    fecha_registro  = models.DateTimeField(auto_now_add=True)
    pin_seguridad   = models.CharField(max_length=128, blank=True, null=True, verbose_name='PIN de Seguridad')

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'

    def __str__(self):
        return f'{self.nombre} ({self.email_empresa})'


class ModuloChoices(models.TextChoices):
    DASHBOARD = 'dashboard', 'Dashboard'
    EQUIPOS = 'equipos', 'Equipos e Hardware'
    CONSUMIBLES = 'consumibles', 'Consumibles'
    ALMACENES = 'almacenes', 'Almacenes y Sedes'
    CATEGORIAS = 'categorias', 'Categorías'
    EMPRESAS = 'empresas', 'Empresas y Clientes'
    HISTORIAL = 'historial', 'Historial de Movimientos'
    VISITAS = 'visitas', 'Visitas y Reportes'

class NivelAcceso(models.IntegerChoices):
    NONE = 0, 'Sin Acceso'
    VIEW = 1, 'Ver'
    MODIFY = 2, 'Ver y Modificar'
    DELETE = 3, 'Ver, Modificar y Eliminar'

class PermisoUsuario(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='permisos')
    modulo = models.CharField(max_length=50, choices=ModuloChoices.choices)
    nivel = models.IntegerField(choices=NivelAcceso.choices, default=NivelAcceso.NONE)

    class Meta:
        verbose_name = 'Permiso de Usuario'
        verbose_name_plural = 'Permisos de Usuarios'
        unique_together = ('user', 'modulo')

    def __str__(self):
        return f"{self.user.nombre} - {self.get_modulo_display()}: {self.get_nivel_display()}"


# ─── Visitas Técnicas ────────────────────────────────────────────────────────

class Visita(models.Model):
    user                  = models.ForeignKey(User, on_delete=models.CASCADE, related_name='visitas_creadas')
    empresa               = models.ForeignKey('Empresa', on_delete=models.CASCADE, related_name='visitas', verbose_name='Empresa')
    almacen               = models.ForeignKey('Almacen', on_delete=models.SET_NULL, null=True, blank=True, related_name='visitas', verbose_name='Sede / Almacén')
    fecha_visita          = models.DateTimeField(default=timezone.now, verbose_name='Fecha de la Visita')
    motivo                = models.CharField(max_length=200, verbose_name='Motivo de la visita')
    actividades_realizadas = models.TextField(verbose_name='Actividades Realizadas')
    empleado_responsable  = models.CharField(max_length=150, verbose_name='Empleado Responsable')
    nombre_atiende        = models.CharField(max_length=150, verbose_name='Persona que Atiende')
    firma_atiende         = models.TextField(blank=True, verbose_name='Firma (Base64)')

    class Meta:
        verbose_name = 'Visita Técnica'
        verbose_name_plural = 'Visitas Técnicas'
        ordering = ['-fecha_visita']

    def __str__(self):
        return f'Visita a {self.empresa.nombre} - {self.fecha_visita.strftime("%Y-%m-%d")}'


class AuditoriaLogin(models.Model):
    email_empresa = models.CharField(max_length=150, verbose_name='Correo Empresa')
    usuario       = models.CharField(max_length=150, verbose_name='Usuario')
    exitoso       = models.BooleanField(default=False)
    ip            = models.CharField(max_length=50, blank=True)
    fecha         = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Auditoría de Login'
        verbose_name_plural = 'Auditorías de Login'
        ordering = ['-fecha']

    def __str__(self):
        estado = 'Exitoso' if self.exitoso else 'Fallido'
        return f"{self.fecha.strftime('%Y-%m-%d %H:%M')} | {self.email_empresa} / {self.usuario} | {estado} ({self.ip})"


# ─── Empresas Clientes ────────────────────────────────────────────────────────

class Empresa(models.Model):
    user      = models.ForeignKey(User, on_delete=models.CASCADE, related_name='empresas', null=True, blank=True)
    nombre    = models.CharField(max_length=150)
    rif       = models.CharField(max_length=30, blank=True, verbose_name='RIF / NIT')
    contacto  = models.CharField(max_length=100, blank=True, verbose_name='Persona de Contacto')
    telefono  = models.CharField(max_length=20, blank=True)
    email     = models.EmailField(max_length=150, blank=True)
    activa    = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Almacen(models.Model):
    empresa     = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='almacenes')
    tipo        = models.CharField(max_length=20, choices=[('almacen', 'Almacén'), ('sede', 'Sede')], default='almacen')
    nombre      = models.CharField(max_length=150)
    direccion   = models.CharField(max_length=200, blank=True, verbose_name='Dirección')
    ciudad      = models.CharField(max_length=80, blank=True)
    responsable = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = 'Almacén'
        verbose_name_plural = 'Almacenes'
        ordering = ['empresa__nombre', 'nombre']

    def __str__(self):
        return f'{self.empresa.nombre} — {self.nombre}'


# ─── Inventario de Equipos & Hardware ────────────────────────────────────────

class CategoriaEquipo(models.Model):
    user   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categorias_equipo', null=True, blank=True)
    nombre = models.CharField(max_length=80)
    icono  = models.CharField(max_length=60, default='fa-desktop',
                              help_text='Clase de FontAwesome, ej: fa-laptop')
    es_pc  = models.BooleanField(default=False, 
                                 help_text='Si es True, se pedirán Procesador, RAM y Disco')
    es_consumible = models.BooleanField(default=False,
                                        help_text='Si es True, esta categoría estará disponible para los Consumibles')

    class Meta:
        verbose_name = 'Categoría de Equipo'
        verbose_name_plural = 'Categorías de Equipos'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Equipo(models.Model):
    ESTADO_CHOICES = [
        ('disponible',    'Disponible'),
        ('asignado',      'Asignado'),
        ('mantenimiento', 'Mantenimiento'),
        ('baja',          'Dado de Baja'),
    ]

    # Identificación
    user           = models.ForeignKey(User, on_delete=models.CASCADE, related_name='equipos', null=True, blank=True)
    empresa        = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Empresa', related_name='equipos')
    codigo         = models.CharField(max_length=20, blank=True,
                                      verbose_name='Código / Asset Tag',
                                      help_text='Déjalo vacío para generar automáticamente (INV-XXXXX)')
    nombre         = models.CharField(max_length=150, verbose_name='Nombre / Descripción')
    marca          = models.CharField(max_length=80, blank=True)
    modelo         = models.CharField(max_length=100, blank=True)
    numero_serie   = models.CharField(max_length=100, blank=True, verbose_name='Número de Serie')

    # Componentes de PC (Opcionales)
    procesador     = models.CharField(max_length=100, blank=True)
    ram            = models.CharField(max_length=50, blank=True, verbose_name='Memoria RAM')
    disco          = models.CharField(max_length=100, blank=True, verbose_name='Disco / Almacenamiento')

    # Clasificación
    categoria      = models.ForeignKey(CategoriaEquipo, on_delete=models.SET_NULL,
                                       null=True, blank=True, verbose_name='Categoría')
    estado         = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='disponible')

    # Almacén / Ubicación
    almacen        = models.ForeignKey(Almacen, on_delete=models.SET_NULL,
                                       null=True, blank=True, verbose_name='Almacén')
    ubicacion      = models.CharField(max_length=150, blank=True,
                                      verbose_name='Ubicación específica',
                                      help_text='Ej: Rack 2, Piso 3, Oficina 401')

    # Custodia
    asignado_a     = models.CharField(max_length=150, blank=True, verbose_name='Asignado a')
    departamento   = models.CharField(max_length=100, blank=True)

    # Fechas
    fecha_compra   = models.DateField(null=True, blank=True, verbose_name='Fecha de Compra')
    fecha_registro = models.DateField(default=timezone.now, verbose_name='Fecha de Registro')
    garantia_hasta = models.DateField(null=True, blank=True, verbose_name='Garantía hasta')

    # Extra
    ip             = models.CharField(max_length=50, blank=True, verbose_name='Dirección IP')
    numero_remoto  = models.CharField(max_length=50, blank=True, verbose_name='Número de Remoto (Anydesk/Rustdesk)')
    observaciones  = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Equipo'
        verbose_name_plural = 'Equipos'
        ordering = ['-fecha_registro', 'codigo']

    def save(self, *args, **kwargs):
        # Auto-generar código si no existe
        if not self.codigo:
            super().save(*args, **kwargs)
            self.codigo = f'INV-{self.pk:05d}'
            super().save(update_fields=['codigo'])
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.codigo} — {self.nombre}'

    def get_estado_display_class(self):
        clases = {
            'disponible':    'badge-available',
            'asignado':      'badge-assigned',
            'mantenimiento': 'badge-maintenance',
            'baja':          'badge-retired',
        }
        return clases.get(self.estado, 'badge-available')
# ─── Consumibles ──────────────────────────────────────────────────────────────

class Consumible(models.Model):
    user            = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consumibles', null=True, blank=True)
    empresa         = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Empresa', related_name='consumibles')
    nombre          = models.CharField(max_length=150, verbose_name='Nombre / Descripción')
    marca           = models.CharField(max_length=80, blank=True)
    modelo          = models.CharField(max_length=100, blank=True)
    
    categoria       = models.ForeignKey(CategoriaEquipo, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Categoría')
    
    cantidad        = models.IntegerField(default=0, verbose_name='Cantidad en Stock')
    cantidad_minima = models.IntegerField(default=0, verbose_name='Cantidad Mínima', help_text='Para alertas de bajo stock')
    
    almacen         = models.ForeignKey(Almacen, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Almacén', related_name='consumibles')
    ubicacion       = models.CharField(max_length=150, blank=True, verbose_name='Ubicación específica', help_text='Ej: Estante A2')
    
    observaciones   = models.TextField(blank=True)
    fecha_registro  = models.DateField(default=timezone.now, verbose_name='Fecha de Registro')

    class Meta:
        verbose_name = 'Consumible'
        verbose_name_plural = 'Consumibles'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre
        
    def stock_bajo(self):
        return self.cantidad <= self.cantidad_minima


# ─── Sitio Web ────────────────────────────────────────────────────────────────

class Servicio(models.Model):
    nombre      = models.CharField(max_length=100)
    descripcion = models.TextField()
    precio      = models.CharField(max_length=50, blank=True)
    imagen      = models.ImageField(upload_to='servicios/', blank=True, null=True)
    slug        = models.SlugField(unique=True)
    destacado   = models.BooleanField(default=False)

    def __str__(self):
        return self.nombre


class CategoriaProyecto(models.Model):
    nombre = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.nombre


class Tecnologia(models.Model):
    nombre = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.nombre


class Proyecto(models.Model):
    nombre          = models.CharField(max_length=100)
    descripcion     = models.TextField()
    categoria       = models.ForeignKey(CategoriaProyecto, on_delete=models.SET_NULL, null=True, blank=True)
    cliente         = models.CharField(max_length=100, blank=True)
    fecha           = models.DateField(blank=True, null=True)
    caracteristicas = models.TextField(blank=True)
    tecnologias     = models.ManyToManyField(Tecnologia, blank=True, related_name='proyectos')
    destacado       = models.BooleanField(default=False)

    def get_caracteristicas_list(self):
        return [c.strip() for c in self.caracteristicas.split('\n') if c.strip()]

    def __str__(self):
        return self.nombre


class ProyectoImagen(models.Model):
    proyecto = models.ForeignKey(Proyecto, related_name='imagenes', on_delete=models.CASCADE)
    imagen   = models.ImageField(upload_to='proyectos/')

    def __str__(self):
        return f"Imagen de {self.proyecto.nombre}"


class Prueba(models.Model):
    nombre = models.CharField(max_length=200)
    fecha  = models.DateField()
    socio  = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


# ─── Historial de Movimientos ─────────────────────────────────────────────────

class HistorialMovimiento(models.Model):
    user           = models.ForeignKey(User, on_delete=models.CASCADE, related_name='historial_movimientos')
    modulo         = models.CharField(max_length=50, help_text='Ej: Equipo, Consumible')
    entidad_id     = models.IntegerField()
    entidad_nombre = models.CharField(max_length=200)
    accion         = models.CharField(max_length=100, help_text='Ej: Creación, Edición, Eliminación, Ajuste de Stock')
    detalles       = models.TextField(blank=True, help_text='Descripción detallada del cambio')
    fecha          = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Historial de Movimiento'
        verbose_name_plural = 'Historial de Movimientos'
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.fecha.strftime('%Y-%m-%d %H:%M')} | {self.modulo} | {self.accion} - {self.entidad_nombre}"


# ─── Proveedores & Garantías ──────────────────────────────────────────────────

class Proveedor(models.Model):
    user           = models.ForeignKey(User, on_delete=models.CASCADE, related_name='proveedores')
    nombre         = models.CharField(max_length=150, verbose_name='Nombre del Proveedor / Empresa')
    contacto       = models.CharField(max_length=100, blank=True, verbose_name='Persona de Contacto')
    telefono       = models.CharField(max_length=30, blank=True)
    email          = models.EmailField(blank=True)
    empresa        = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, related_name='proveedores')
    notas          = models.TextField(blank=True)
    fecha_registro = models.DateField(default=timezone.now)

    class Meta:
        verbose_name = 'Proveedor'
        verbose_name_plural = 'Proveedores'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


# ─── Licencias & Software ─────────────────────────────────────────────────────

class LicenciaSoftware(models.Model):
    TIPO_CHOICES = [
        ('Suscripción', 'Suscripción'),
        ('Perpetua', 'Perpetua'),
        ('OEM', 'OEM'),
        ('Libre', 'Libre / Open Source'),
    ]

    user             = models.ForeignKey(User, on_delete=models.CASCADE, related_name='licencias')
    nombre           = models.CharField(max_length=150, verbose_name='Nombre del Software / Licencia')
    proveedor_vendor = models.CharField(max_length=100, blank=True, verbose_name='Proveedor / Desarrollador')
    tipo_licencia    = models.CharField(max_length=50, choices=TIPO_CHOICES, default='Suscripción')
    total_licencias  = models.IntegerField(default=1, verbose_name='Licencias Totales')
    licencias_usadas = models.IntegerField(default=0, verbose_name='Licencias Asignadas')
    empresa          = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, related_name='licencias')
    fecha_compra     = models.DateField(null=True, blank=True)
    fecha_expiracion = models.DateField(null=True, blank=True, verbose_name='Fecha de Expiración')
    costo            = models.CharField(max_length=50, blank=True)
    observaciones    = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Licencia de Software'
        verbose_name_plural = 'Licencias de Software'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre

    def disponibles(self):
        return max(0, self.total_licencias - self.licencias_usadas)


# ─── Mantenimiento Programado ─────────────────────────────────────────────────

class Mantenimiento(models.Model):
    TIPO_CHOICES = [
        ('Preventivo', 'Preventivo'),
        ('Correctivo', 'Correctivo'),
        ('Revisión', 'Revisión / Auditoría'),
    ]

    ESTADO_CHOICES = [
        ('Programado', 'Programado'),
        ('En curso', 'En curso'),
        ('Realizado', 'Realizado'),
        ('Vencido', 'Vencido'),
    ]

    user            = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mantenimientos')
    titulo          = models.CharField(max_length=150, verbose_name='Título de Mantenimiento')
    tipo            = models.CharField(max_length=50, choices=TIPO_CHOICES, default='Preventivo')
    equipo          = models.ForeignKey(Equipo, on_delete=models.SET_NULL, null=True, blank=True, related_name='mantenimientos')
    frecuencia_dias = models.IntegerField(default=30, verbose_name='Frecuencia (Días)')
    ultima_fecha    = models.DateField(null=True, blank=True, verbose_name='Última Ejecución')
    proxima_fecha   = models.DateField(null=True, blank=True, verbose_name='Próxima Fecha')
    responsable     = models.CharField(max_length=100, blank=True)
    estado          = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='Programado')
    notas           = models.TextField(blank=True)
    fecha_registro  = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Mantenimiento'
        verbose_name_plural = 'Mantenimientos'
        ordering = ['proxima_fecha', 'titulo']

    def __str__(self):
        return self.titulo


# ─── Servidores e Infraestructura ──────────────────────────────────────────────

class Servidor(models.Model):
    ESTADO_CHOICES = [
        ('Activo', 'Activo'),
        ('Mantenimiento', 'Mantenimiento'),
        ('Baja', 'Dado de Baja'),
    ]

    user              = models.ForeignKey(User, on_delete=models.CASCADE, related_name='servidores')
    nombre            = models.CharField(max_length=150, verbose_name='Nombre del Servidor / Hostname')
    ip                = models.CharField(max_length=50, blank=True, verbose_name='Dirección IP')
    sistema_operativo = models.CharField(max_length=100, blank=True, verbose_name='Sistema Operativo')
    rol               = models.CharField(max_length=100, blank=True, verbose_name='Rol / Función')
    cpu               = models.CharField(max_length=50, blank=True)
    ram               = models.CharField(max_length=50, blank=True)
    disco             = models.CharField(max_length=100, blank=True)
    ubicacion         = models.CharField(max_length=150, blank=True, verbose_name='Ubicación / Datacenter')
    empresa           = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, related_name='servidores')
    estado            = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='Activo')
    notas             = models.TextField(blank=True)
    fecha_registro    = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Servidor'
        verbose_name_plural = 'Servidores'
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.ip})' if self.ip else self.nombre


# ─── Backups y Copias de Seguridad ─────────────────────────────────────────────

class Backup(models.Model):
    TIPO_CHOICES = [
        ('Completo', 'Completo'),
        ('Incremental', 'Incremental'),
        ('Diferencial', 'Diferencial'),
        ('Snapshot', 'Snapshot'),
    ]

    FRECUENCIA_CHOICES = [
        ('Diario', 'Diario'),
        ('Semanal', 'Semanal'),
        ('Mensual', 'Mensual'),
    ]

    ESTADO_CHOICES = [
        ('OK', 'OK / Éxito'),
        ('Atrasado', 'Atrasado'),
        ('Falló', 'Falló'),
    ]

    user              = models.ForeignKey(User, on_delete=models.CASCADE, related_name='backups')
    nombre            = models.CharField(max_length=150, verbose_name='Nombre de la Tarea / Sistema')
    tipo_backup       = models.CharField(max_length=50, choices=TIPO_CHOICES, default='Completo')
    frecuencia        = models.CharField(max_length=50, choices=FRECUENCIA_CHOICES, default='Diario')
    ultima_ejecucion  = models.DateField(null=True, blank=True, verbose_name='Última Ejecución Exitosa')
    proxima_ejecucion = models.DateField(null=True, blank=True, verbose_name='Próxima Ejecución')
    ubicacion_destino = models.CharField(max_length=150, blank=True, verbose_name='Destino / Nube / NAS')
    responsable       = models.CharField(max_length=100, blank=True)
    estado            = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='OK')
    notas             = models.TextField(blank=True)
    fecha_registro    = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Copia de Seguridad'
        verbose_name_plural = 'Copias de Seguridad'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


# ─── Documentación Técnica & Redes ─────────────────────────────────────────────

class DocumentacionRed(models.Model):
    TIPO_CHOICES = [
        ('Switch', 'Switch'),
        ('Router', 'Router'),
        ('Firewall', 'Firewall'),
        ('Access Point', 'Access Point'),
        ('Servidor', 'Servidor'),
        ('VLAN', 'VLAN'),
        ('Otro', 'Otro'),
    ]

    user             = models.ForeignKey(User, on_delete=models.CASCADE, related_name='redes')
    nombre           = models.CharField(max_length=150, verbose_name='Nombre del Dispositivo / Nodo')
    tipo_dispositivo = models.CharField(max_length=50, choices=TIPO_CHOICES, default='Switch')
    ip_address       = models.CharField(max_length=50, blank=True, verbose_name='Dirección IP')
    vlan             = models.CharField(max_length=50, blank=True, verbose_name='VLAN / Segmento')
    ubicacion        = models.CharField(max_length=150, blank=True)
    empresa          = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, related_name='redes')
    notas            = models.TextField(blank=True)
    pos_x            = models.FloatField(null=True, blank=True)
    pos_y            = models.FloatField(null=True, blank=True)
    fecha_registro   = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Documentación de Red'
        verbose_name_plural = 'Documentación de Redes'
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.tipo_dispositivo})'


class EnlaceRed(models.Model):
    user     = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enlaces_red')
    origen   = models.ForeignKey(DocumentacionRed, on_delete=models.CASCADE, related_name='enlaces_origen')
    destino  = models.ForeignKey(DocumentacionRed, on_delete=models.CASCADE, related_name='enlaces_destino')
    etiqueta = models.CharField(max_length=100, blank=True, verbose_name='Etiqueta / Puerto / Tipo Enlace')

    class Meta:
        verbose_name = 'Enlace de Red'
        verbose_name_plural = 'Enlaces de Red'

    def __str__(self):
        return f'{self.origen.nombre} ➔ {self.destino.nombre}'


# ─── Mesa de Ayuda / Tickets ───────────────────────────────────────────────────

class Ticket(models.Model):
    CATEGORIA_CHOICES = [
        ('Hardware', 'Hardware'),
        ('Software', 'Software'),
        ('Redes', 'Redes'),
        ('Accesos y usuarios', 'Accesos y usuarios'),
        ('Otro', 'Otro'),
    ]

    PRIORIDAD_CHOICES = [
        ('Baja', 'Baja'),
        ('Media', 'Media'),
        ('Alta', 'Alta'),
        ('Urgente', 'Urgente'),
    ]

    ESTADO_CHOICES = [
        ('Abierto', 'Abierto'),
        ('En progreso', 'En progreso'),
        ('Esperando repuesto', 'Esperando repuesto'),
        ('Resuelto', 'Resuelto'),
        ('Cerrado', 'Cerrado'),
    ]

    user                = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    titulo              = models.CharField(max_length=150, verbose_name='Título del Ticket / Asunto')
    descripcion         = models.TextField(blank=True)
    categoria           = models.CharField(max_length=50, choices=CATEGORIA_CHOICES, default='Hardware')
    prioridad           = models.CharField(max_length=20, choices=PRIORIDAD_CHOICES, default='Media')
    estado              = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='Abierto')
    solicitante         = models.CharField(max_length=100, blank=True, verbose_name='Solicitante / Usuario')
    asignado_a          = models.CharField(max_length=100, blank=True, verbose_name='Técnico Asignado')
    fecha_creacion      = models.DateTimeField(default=timezone.now)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Ticket'
        verbose_name_plural = 'Tickets de Soporte'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f'#{self.pk} - {self.titulo}'


class TicketActualizacion(models.Model):
    ticket       = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='actualizaciones')
    user         = models.ForeignKey(User, on_delete=models.CASCADE)
    nota         = models.TextField()
    estado_nuevo = models.CharField(max_length=30, blank=True)
    fecha        = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Actualización de Ticket'
        verbose_name_plural = 'Actualizaciones de Tickets'
        ordering = ['fecha']

    def __str__(self):
        return f'Actualización ticket #{self.ticket.pk} por {self.user.nombre}'


# ─── Base de Conocimiento ─────────────────────────────────────────────────────

class ArticuloKB(models.Model):
    user           = models.ForeignKey(User, on_delete=models.CASCADE, related_name='articulos_kb')
    titulo         = models.CharField(max_length=200, verbose_name='Título del Artículo')
    categoria      = models.CharField(max_length=100, blank=True)
    contenido      = models.TextField()
    autor          = models.CharField(max_length=100, blank=True)
    fecha_creacion = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Artículo Base de Conocimiento'
        verbose_name_plural = 'Artículos Base de Conocimiento'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return self.titulo

# ─── Perfiles y Credenciales ───────────────────────────────────────────────────

class Perfil(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='perfiles')
    empresa = models.ForeignKey('Empresa', on_delete=models.SET_NULL, null=True, blank=True, related_name='perfiles')
    nombre_perfil = models.CharField(max_length=150, verbose_name='Nombre del Perfil')
    notas = models.TextField(blank=True, null=True, verbose_name='Notas del Perfil')
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Perfil'
        verbose_name_plural = 'Perfiles'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return self.nombre_perfil

class Credencial(models.Model):
    perfil = models.ForeignKey(Perfil, on_delete=models.CASCADE, related_name='credenciales')
    tipo_credencial = models.CharField(max_length=100, blank=True, null=True, verbose_name='Tipo de Credencial')
    usuario_credencial = models.CharField(max_length=150, verbose_name='Usuario / Correo')
    password_encriptada = models.TextField(verbose_name='Contraseña Encriptada')
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Credencial'
        verbose_name_plural = 'Credenciales'
        ordering = ['fecha_creacion']

    def __str__(self):
        return f"{self.perfil.nombre_perfil} - {self.usuario_credencial}"
