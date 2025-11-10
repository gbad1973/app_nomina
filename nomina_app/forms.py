from django import forms
from .models import Empresa, Empleado, TipoIncidencia, Incidencia, Periodo
from datetime import date 

class EmpresaForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['nombre', 'rfc', 'direccion', 'telefono', 'email', 'activa']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'rfc': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

class EmpleadoForm(forms.ModelForm):
    class Meta:
        model = Empleado
        fields = [
            'empresa', 'numero_empleado', 'nombre', 'rfc', 'curp', 'nss',
            'puesto', 'departamento', 'sueldo_diario', 'sdi', 
            'tiene_infonavit', 'descuento_infonavit', 'banco', 'clabe', 
            'cuenta', 'fecha_alta', 'fecha_baja', 'activo'
        ]
        widgets = {
            'empresa': forms.Select(attrs={'class': 'form-control'}),
            'numero_empleado': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'rfc': forms.TextInput(attrs={'class': 'form-control'}),
            'curp': forms.TextInput(attrs={'class': 'form-control'}),
            'nss': forms.TextInput(attrs={'class': 'form-control'}),
            'puesto': forms.TextInput(attrs={'class': 'form-control'}),
            'departamento': forms.TextInput(attrs={'class': 'form-control'}),
            'sueldo_diario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'sdi': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'descuento_infonavit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'banco': forms.TextInput(attrs={'class': 'form-control'}),
            'clabe': forms.TextInput(attrs={'class': 'form-control'}),
            'cuenta': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_alta': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_baja': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

class TipoIncidenciaForm(forms.ModelForm):
    class Meta:
        model = TipoIncidencia
        fields = ['nombre', 'tipo', 'tipo_valor', 'descripcion', 'afecta_sueldo']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'tipo_valor': forms.Select(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class IncidenciaForm(forms.ModelForm):
    class Meta:
        model = Incidencia
        fields = [
            'empleado', 'tipo_incidencia', 'periodo',
            'fecha', 'fecha_inicio', 'fecha_fin', 'dias_varios',
            'valor', 'observaciones'
        ]
        widgets = {
            'empleado': forms.Select(attrs={'class': 'form-control'}),
            'tipo_incidencia': forms.Select(attrs={'class': 'form-control'}),
            'periodo': forms.Select(attrs={'class': 'form-control'}),
            'fecha': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'fecha_inicio': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'fecha_fin': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'dias_varios': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 4,6,9'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        # aceptar empresa_id tanto en kwargs directos como por posición para compatibilidad
        empresa_id = kwargs.pop('empresa_id', None)
        super().__init__(*args, **kwargs)

        # Si se pasó empresa_id, filtrar empleados y periodos
        if empresa_id:
            self.fields['empleado'].queryset = Empleado.objects.filter(empresa_id=empresa_id, activo=True).order_by('nombre')
            self.fields['periodo'].queryset = Periodo.objects.filter(empresa_id=empresa_id).order_by('-fecha_inicio')
        else:
            # Por defecto vacío hasta que el usuario seleccione empresa vía GET en tu template
            self.fields['empleado'].queryset = Empleado.objects.none()
            self.fields['periodo'].queryset = Periodo.objects.none()

        # inicializar campo fecha con hoy
        self.fields['fecha'].initial = date.today()

    def clean_dias_varios(self):
        dias = self.cleaned_data.get('dias_varios')
        if dias:
            # permitir solo números y comas (espacios se toleran)
            cleaned = dias.replace(' ', '')
            for part in cleaned.split(','):
                if not part:
                    continue
                if not part.isdigit():
                    raise forms.ValidationError("dias_varios debe contener solo números separados por comas, ej. 4,6,9")
            return cleaned
        return dias

    def clean(self):
        cleaned = super().clean()
        fecha_inicio = cleaned.get('fecha_inicio')
        fecha_fin = cleaned.get('fecha_fin')
        dias_varios = cleaned.get('dias_varios')
        fecha = cleaned.get('fecha')

        # No es obligatorio tener rango o dias_varios; pero si hay rango validar orden
        if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
            raise forms.ValidationError("La fecha inicio no puede ser posterior a la fecha fin")

        # Si el tipo es FALTA podríamos exigir al menos fecha/fecha_inicio/dias_varios
        tipo = cleaned.get('tipo_incidencia')
        if tipo and tipo.tipo == 'FALTA':
            if not (fecha or (fecha_inicio and fecha_fin) or dias_varios):
                raise forms.ValidationError("Para faltas debes indicar una fecha, un rango (fecha_inicio/fecha_fin) o días varios (ej. 4,6,9)")

        return cleaned


class PeriodoForm(forms.ModelForm):
    class Meta:
        model = Periodo
        fields = ['empresa', 'numero', 'tipo', 'fecha_inicio', 'fecha_fin', 'fecha_pago', 'cerrado', 'activo']
        widgets = {
            'empresa': forms.Select(attrs={'class': 'form-control'}),
            'numero': forms.TextInput(attrs={'class': 'form-control'}),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'fecha_inicio': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_pago': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }