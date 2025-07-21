from django.db import models

class Servicio(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    precio = models.CharField(max_length=50, blank=True)  # Puede ser texto como "$25" o "Consultar"
    imagen = models.ImageField(upload_to='servicios/', blank=True, null=True)
    slug = models.SlugField(unique=True)
    destacado = models.BooleanField(default=False)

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
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    categoria = models.ForeignKey(CategoriaProyecto, on_delete=models.SET_NULL, null=True, blank=True)
    cliente = models.CharField(max_length=100, blank=True)
    fecha = models.DateField(blank=True, null=True)  # <-- Cambiado a DateField
    caracteristicas = models.TextField(blank=True)  # Guarda como texto separado por saltos de línea
    tecnologias = models.ManyToManyField(Tecnologia, blank=True, related_name='proyectos')
    destacado = models.BooleanField(default=False)

    def get_caracteristicas_list(self):
        return [c.strip() for c in self.caracteristicas.split('\n') if c.strip()]

    def __str__(self):
        return self.nombre

class ProyectoImagen(models.Model):
    proyecto = models.ForeignKey(Proyecto, related_name='imagenes', on_delete=models.CASCADE)
    imagen = models.ImageField(upload_to='proyectos/')

    def __str__(self):
        return f"Imagen de {self.proyecto.nombre}"
    
class Prueba(models.Model):
    nombre = models.CharField(max_length=200)
    fecha = models.DateField()
    socio = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre