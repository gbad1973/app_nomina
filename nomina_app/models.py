from django.db import models
from datetime import date
from decimal import Decimal

class Empresa(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    rfc = models.CharField(max_length=13, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    activa = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['nombre']
        
        

class Empleado(models.Model):
    empresa = models.ForeignKey(
        Empresa, 
        on_delete=models.CASCADE,
        related_name='empleados',
        verbose_name='Empresa'
    )
    numero_empleado = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=150)
    
    rfc = models.CharField(max_length=20, blank=True, null=True)
    curp = models.CharField(max_length=20, blank=True, null=True)
    nss = models.CharField(max_length=20, blank=True, null=True)
    puesto = models.CharField(max_length=100, blank=True, null=True)
    departamento = models.CharField(max_length=100, blank=True, null=True)
    sueldo_diario = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    sdi = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # NUEVOS CAMPOS PARA INFONAVIT
    tiene_infonavit = models.BooleanField(default=False)
    descuento_infonavit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    banco = models.CharField(max_length=50, blank=True, null=True)
    clabe = models.CharField(max_length=20, blank=True, null=True)
    cuenta = models.CharField(max_length=20, blank=True, null=True)
    fecha_alta = models.DateField(blank=True, null=True)
    fecha_baja = models.DateField(blank=True, null=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        ordering = ['numero_empleado']

    def __str__(self):
        return f"{self.numero_empleado} - {self.nombre}"
    
    

class Periodo(models.Model):
    TIPO_CHOICES = [
        ('SEMANA', 'Semana'),
        ('QUINCENA', 'Quincena'),
    ]
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='periodos',
        verbose_name='Empresa'
    )
    numero = models.CharField(max_length=10)
    
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, default='QUINCENA')
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    fecha_pago = models.DateField()
    cerrado = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = ['empresa', 'numero', 'tipo']
        verbose_name = 'Periodo'
        verbose_name_plural = 'Periodos'
        ordering = ['-fecha_inicio']

    def __str__(self):
        return f"{self.empresa.nombre} - {self.tipo} {self.numero} ({self.fecha_inicio} - {self.fecha_fin})"
    
    def dias_laborables(self):
        """Calcula los días laborables en el periodo"""
        return (self.fecha_fin - self.fecha_inicio).days + 1



class TipoIncidencia(models.Model):
    TIPO_CHOICES = [
        ('FALTA', 'Falta'),
        ('RETARDO', 'Retardo'),
        ('BONO', 'Bono'),
        ('HORA_EXTRA', 'Hora Extra'),
        ('ISR', 'ISR'),
        ('INFONAVIT', 'Infonavit'),
        ('COMISION', 'Comisión'),
        ('PRESTAMO', 'Préstamo'),
        ('OTRO', 'Otro'),
    ]
    
    TIPO_VALOR_CHOICES = [
        ('DIAS', 'Días'),
        ('HORAS', 'Horas'),
        ('MONTO', 'Monto'),
        ('PORCENTAJE', 'Porcentaje'),
    ]
    
    nombre = models.CharField(max_length=100, unique=True)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='OTRO')
    tipo_valor = models.CharField(max_length=10, choices=TIPO_VALOR_CHOICES, default='MONTO')  # NUEVO CAMPO
    descripcion = models.TextField(blank=True, null=True)
    afecta_sueldo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Tipo de Incidencia'
        verbose_name_plural = 'Tipos de Incidencia'

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"
    
    
    
    

class Incidencia(models.Model):
    empleado = models.ForeignKey('Empleado', on_delete=models.CASCADE, related_name='incidencias')
    tipo_incidencia = models.ForeignKey('TipoIncidencia', on_delete=models.PROTECT)
    periodo = models.ForeignKey('Periodo', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Fecha "principal" (por compatibilidad con tu UI)
    fecha = models.DateField(null=True, blank=True)

    # Rangos o días corridos
    fecha_inicio = models.DateField(null=True, blank=True)
    fecha_fin = models.DateField(null=True, blank=True)

    # Días varios (formato: "4,6,9" — días del mes o números relativos según tu convención)
    dias_varios = models.CharField(max_length=200, null=True, blank=True,
                                   help_text="Lista de días separados por comas, ej. 4,6,9")

    # Valor numérico (por ejemplo: monto, número de horas, número de faltas si usas valor)
    valor = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    observaciones = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.empleado} - {self.tipo_incidencia} - {self.fecha or self.periodo or ''}"