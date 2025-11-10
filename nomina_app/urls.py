from django.urls import path
from . import views

urlpatterns = [
    # Páginas principales
    path('', views.inicio, name='inicio'),
    path('nomina/', views.vista_nomina_personalizable, name='nomina_personalizable'),

    # Empresas
    path('empresas/', views.lista_empresas, name='lista_empresas'),
    path('empresas/nueva/', views.nueva_empresa, name='nueva_empresa'),
    path('empresas/editar/<int:empresa_id>/', views.editar_empresa, name='editar_empresa'),
    path('empresas/eliminar/<int:empresa_id>/', views.eliminar_empresa, name='eliminar_empresa'),

    # Empleados
    path('empleados/', views.lista_empleados, name='lista_empleados'),
    path('empleados/nuevo/', views.nuevo_empleado, name='nuevo_empleado'),
    path('empleados/editar/<int:empleado_id>/', views.editar_empleado, name='editar_empleado'),
    path('empleados/eliminar/<int:empleado_id>/', views.eliminar_empleado, name='eliminar_empleado'),

    # Tipos de Incidencia
    path('tipos-incidencia/', views.lista_tipos_incidencia, name='lista_tipos_incidencia'),
    path('tipos-incidencia/nuevo/', views.nuevo_tipo_incidencia, name='nuevo_tipo_incidencia'),
    path('tipos-incidencia/editar/<int:tipo_id>/', views.editar_tipo_incidencia, name='editar_tipo_incidencia'),
    path('tipos-incidencia/eliminar/<int:tipo_id>/', views.eliminar_tipo_incidencia, name='eliminar_tipo_incidencia'),

    # Incidencias
    path('incidencias/', views.lista_incidencias, name='lista_incidencias'),
    path('incidencias/nueva/', views.nueva_incidencia, name='nueva_incidencia'),
    path('incidencias/editar/<int:incidencia_id>/', views.editar_incidencia, name='editar_incidencia'),
    path('incidencias/eliminar/<int:incidencia_id>/', views.eliminar_incidencia, name='eliminar_incidencia'),

    # Periodos
    path('periodos/', views.lista_periodos, name='lista_periodos'),
    path('periodos/nuevo/', views.nuevo_periodo, name='nuevo_periodo'),
    path('periodos/editar/<int:periodo_id>/', views.editar_periodo, name='editar_periodo'),

    # APIs
    path('api/empleados-por-empresa/<int:empresa_id>/', views.api_empleados_por_empresa, name='api_empleados_por_empresa'),
    path('api/periodos-por-empresa/<int:empresa_id>/', views.api_periodos_por_empresa, name='api_periodos_por_empresa'),
    path('api/nomina-data/', views.api_nomina_data, name='api_nomina_data'),
    path('api/descargar-excel/', views.descargar_excel, name='descargar_excel'),
]
