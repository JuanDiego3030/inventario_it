from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.login_view, name='login'),
    path('registro/', views.registro_view, name='registro'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('historial/', views.historial_movimientos, name='historial'),
    path('historial/exportar/excel/', views.exportar_auditoria_excel, name='exportar_auditoria_excel'),
    path('historial/exportar/pdf/', views.exportar_auditoria_pdf, name='exportar_auditoria_pdf'),
    path('seguridad/logins/', views.seguridad_logins, name='seguridad_logins'),
    path('perfil/', views.perfil_usuario, name='perfil'),
    path('set-empresa-activa/', views.set_empresa_activa, name='set_empresa_activa'),

    # ─── Visitas Técnicas ─────────────────────────────────────────────────────
    path('visitas/', views.visitas_lista, name='visitas_lista'),
    path('visitas/nueva/', views.visita_nueva, name='visita_nueva'),
    path('visitas/<int:pk>/', views.visita_detalle, name='visita_detalle'),
    path('visitas/<int:pk>/eliminar/', views.visita_eliminar, name='visita_eliminar'),

    # ─── Inventario de Equipos & Hardware ─────────────────────────────────────
    path('inventario/equipos/', views.equipos_lista, name='equipos_lista'),
    path('inventario/equipos/nuevo/', views.equipo_nuevo, name='equipo_nuevo'),
    path('inventario/equipos/<int:pk>/editar/', views.equipo_editar, name='equipo_editar'),
    path('inventario/equipos/<int:pk>/eliminar/', views.equipo_eliminar, name='equipo_eliminar'),
    path('inventario/equipos/exportar/excel/', views.exportar_equipos_excel, name='exportar_equipos_excel'),
    path('inventario/equipos/exportar/pdf/', views.exportar_equipos_pdf, name='exportar_equipos_pdf'),

    # ─── Empresas Clientes ─────────────────────────────────────────────────────
    path('inventario/empresas/', views.empresas_lista, name='empresas_lista'),
    path('inventario/empresas/nueva/', views.empresa_nueva, name='empresa_nueva'),
    path('inventario/empresas/<int:pk>/editar/', views.empresa_editar, name='empresa_editar'),
    path('inventario/empresas/<int:pk>/eliminar/', views.empresa_eliminar, name='empresa_eliminar'),

    # ─── Almacenes ─────────────────────────────────────────────────────────────
    path('inventario/almacenes/', views.almacenes_lista, name='almacenes_lista'),
    path('inventario/almacenes/nuevo/', views.almacen_nuevo, name='almacen_nuevo'),
    path('inventario/almacenes/<int:pk>/editar/', views.almacen_editar, name='almacen_editar'),
    path('inventario/almacenes/<int:pk>/eliminar/', views.almacen_eliminar, name='almacen_eliminar'),

    # ─── Categorías de Equipos ──────────────────────────────────────────────────
    path('inventario/categorias/', views.categorias_lista, name='categorias_lista'),
    path('inventario/categorias/nueva/', views.categoria_nueva, name='categoria_nueva'),
    path('inventario/categorias/<int:pk>/editar/', views.categoria_editar, name='categoria_editar'),
    path('inventario/categorias/<int:pk>/eliminar/', views.categoria_eliminar, name='categoria_eliminar'),

    # ─── Consumibles ────────────────────────────────────────────────────────────
    path('inventario/consumibles/', views.consumibles_lista, name='consumibles_lista'),
    path('inventario/consumibles/nuevo/', views.consumible_nuevo, name='consumible_nuevo'),
    path('inventario/consumibles/<int:pk>/editar/', views.consumible_editar, name='consumible_editar'),
    path('inventario/consumibles/<int:pk>/eliminar/', views.consumible_eliminar, name='consumible_eliminar'),
    path('inventario/consumibles/<int:pk>/ajustar/', views.consumible_ajustar, name='consumible_ajustar'),
    path('inventario/consumibles/exportar/excel/', views.exportar_consumibles_excel, name='exportar_consumibles_excel'),
    path('inventario/consumibles/exportar/pdf/', views.exportar_consumibles_pdf, name='exportar_consumibles_pdf'),

    # ─── Proveedores & Garantías ────────────────────────────────────────────────
    path('inventario/proveedores/', views.proveedores_lista, name='proveedores_lista'),
    path('inventario/proveedores/nuevo/', views.proveedor_nuevo, name='proveedor_nuevo'),
    path('inventario/proveedores/<int:pk>/editar/', views.proveedor_editar, name='proveedor_editar'),
    path('inventario/proveedores/<int:pk>/eliminar/', views.proveedor_eliminar, name='proveedor_eliminar'),

    # ─── Licencias & Software ───────────────────────────────────────────────────
    path('inventario/licencias/', views.licencias_lista, name='licencias_lista'),
    path('inventario/licencias/nueva/', views.licencia_nueva, name='licencia_nueva'),
    path('inventario/licencias/<int:pk>/editar/', views.licencia_editar, name='licencia_editar'),
    path('inventario/licencias/<int:pk>/eliminar/', views.licencia_eliminar, name='licencia_eliminar'),

    # ─── Mantenimiento Programado ───────────────────────────────────────────────
    path('inventario/mantenimiento/', views.mantenimiento_lista, name='mantenimiento_lista'),
    path('inventario/mantenimiento/nuevo/', views.mantenimiento_nuevo, name='mantenimiento_nuevo'),
    path('inventario/mantenimiento/descargar-script/', views.descargar_script_mantenimiento, name='descargar_script_mantenimiento'),
    path('inventario/mantenimiento/<int:pk>/editar/', views.mantenimiento_editar, name='mantenimiento_editar'),
    path('inventario/mantenimiento/<int:pk>/realizado/', views.mantenimiento_realizado, name='mantenimiento_realizado'),
    path('inventario/mantenimiento/<int:pk>/eliminar/', views.mantenimiento_eliminar, name='mantenimiento_eliminar'),
    path('api/mantenimiento/registrar/', views.api_registrar_mantenimiento, name='api_registrar_mantenimiento'),

    # ─── Servidores e Infraestructura ───────────────────────────────────────────
    path('inventario/servidores/', views.servidores_lista, name='servidores_lista'),
    path('inventario/servidores/nuevo/', views.servidor_nuevo, name='servidor_nuevo'),
    path('inventario/servidores/<int:pk>/editar/', views.servidor_editar, name='servidor_editar'),
    path('inventario/servidores/<int:pk>/eliminar/', views.servidor_eliminar, name='servidor_eliminar'),

    # ─── Backups y Copias de Seguridad ──────────────────────────────────────────
    path('inventario/backups/', views.backups_lista, name='backups_lista'),
    path('inventario/backups/nuevo/', views.backup_nuevo, name='backup_nuevo'),
    path('inventario/backups/<int:pk>/editar/', views.backup_editar, name='backup_editar'),
    path('inventario/backups/<int:pk>/eliminar/', views.backup_eliminar, name='backup_eliminar'),

    # ─── Documentación Técnica & Redes ──────────────────────────────────────────
    path('inventario/redes/', views.netdocs_lista, name='netdocs_lista'),
    path('inventario/redes/nuevo/', views.netdoc_nuevo, name='netdoc_nuevo'),
    path('inventario/redes/<int:pk>/editar/', views.netdoc_editar, name='netdoc_editar'),
    path('inventario/redes/<int:pk>/eliminar/', views.netdoc_eliminar, name='netdoc_eliminar'),
    path('inventario/redes/enlaces/nuevo/', views.netdoc_link_nuevo, name='netdoc_link_nuevo'),
    path('inventario/redes/enlaces/<int:pk>/eliminar/', views.netdoc_link_eliminar, name='netdoc_link_eliminar'),
    path('inventario/redes/api/enlaces/crear/', views.netdoc_api_enlace_crear, name='netdoc_api_enlace_crear'),
    path('inventario/redes/api/enlaces/<int:pk>/eliminar/', views.netdoc_api_enlace_eliminar, name='netdoc_api_enlace_eliminar'),
    path('inventario/redes/api/nodos/<int:pk>/posicion/', views.netdoc_api_guardar_posicion, name='netdoc_api_guardar_posicion'),
    path('inventario/redes/api/nodos/posiciones_bulk/', views.netdoc_api_guardar_posiciones_bulk, name='netdoc_api_guardar_posiciones_bulk'),

    # ─── Mesa de Ayuda / Tickets ────────────────────────────────────────────────
    path('inventario/tickets/', views.tickets_lista, name='tickets_lista'),
    path('inventario/tickets/nuevo/', views.ticket_nuevo, name='ticket_nuevo'),
    path('inventario/tickets/<int:pk>/', views.ticket_detalle, name='ticket_detalle'),
    path('inventario/tickets/<int:pk>/eliminar/', views.ticket_eliminar, name='ticket_eliminar'),

    # ─── Base de Conocimiento (KB) ──────────────────────────────────────────────
    path('inventario/kb/', views.kb_lista, name='kb_lista'),
    path('inventario/kb/nuevo/', views.kb_nuevo, name='kb_nuevo'),
    path('inventario/kb/<int:pk>/', views.kb_detalle, name='kb_detalle'),
    path('inventario/kb/<int:pk>/editar/', views.kb_editar, name='kb_editar'),
    path('inventario/kb/<int:pk>/eliminar/', views.kb_eliminar, name='kb_eliminar'),

    # ─── Gestión de Empleados ───────────────────────────────────────────────────
    path('empleados/', views.empleados_lista, name='empleados_lista'),
    path('empleados/nuevo/', views.empleado_nuevo, name='empleado_nuevo'),
    path('empleados/<int:pk>/editar/', views.empleado_editar, name='empleado_editar'),
    path('empleados/<int:pk>/eliminar/', views.empleado_eliminar, name='empleado_eliminar'),

    # ─── Perfiles y Credenciales ───────────────────────────────────────────────
    path('inventario/perfiles/', views.perfiles_lista, name='perfiles_lista'),
    path('inventario/perfiles/<int:pk>/editar/', views.perfil_editar, name='perfil_editar'),
    path('inventario/perfiles/<int:pk>/eliminar/', views.perfil_eliminar, name='perfil_eliminar'),
    path('api/perfiles/ver-perfil/', views.perfiles_api_ver_perfil, name='perfiles_api_ver_perfil'),

    # ─── API JSON ──────────────────────────────────────────────────────────────
    path('api/almacenes/<int:empresa_id>/', views.api_almacenes_empresa, name='api_almacenes_empresa'),
]