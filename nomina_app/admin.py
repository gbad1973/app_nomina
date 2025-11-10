# Register your models here.

from django.contrib import admin
from import_export import resources, fields
from import_export.admin import ImportExportMixin
from import_export.widgets import ForeignKeyWidget
from .models import Empleado, Empresa


# ===============================
#  WIDGET PERSONALIZADO DE EMPRESA
# ===============================
class CustomEmpresaWidget(ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if not value:
            return None
        value = value.strip()
        empresa, _ = Empresa.objects.get_or_create(nombre=value)
        return empresa


# ===============================
#  RECURSO PARA IMPORTAR EMPLEADOS
# ===============================
class EmpleadoResource(resources.ModelResource):
    empresa = fields.Field(
        column_name='empresa',
        attribute='empresa',
        widget=CustomEmpresaWidget(Empresa, 'nombre')
    )

    class Meta:
        model = Empleado
        import_id_fields = ('numero_empleado',)
        fields = (
            'empresa', 'numero_empleado', 'nombre', 'rfc', 'curp', 'nss',
            'puesto', 'departamento', 'sueldo_diario', 'sdi',
            'banco', 'clabe', 'cuenta', 'fecha_alta', 'fecha_baja', 'activo',
        )
        #skip_unchanged = True
        report_skipped = True
        clean_model_instances = True


# ===============================
#  ADMINISTRACIÓN DE EMPLEADOS
# ===============================
class EmpleadoAdmin(ImportExportMixin, admin.ModelAdmin):
    resource_class = EmpleadoResource
    list_display = ['numero_empleado', 'nombre', 'empresa', 'puesto', 'departamento', 'sueldo_diario', 'activo']
    list_filter = ['empresa', 'departamento', 'activo']
    search_fields = ['numero_empleado', 'nombre', 'puesto', 'departamento']


admin.site.register(Empleado, EmpleadoAdmin)
admin.site.register(Empresa)
