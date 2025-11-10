from django.shortcuts import render, redirect, get_object_or_404
from .forms import EmpresaForm, EmpleadoForm, TipoIncidenciaForm, IncidenciaForm, PeriodoForm
from .models import Empresa, Empleado, TipoIncidencia, Incidencia, Periodo
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
import json
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from decimal import Decimal
from datetime import date, datetime, timedelta
from .utils import calcular_nomina_empleado_basico as calcular_nomina_empleado  # si la tienes en utils, si no deja tu import actual
from nomina_app.models import Empleado
from nomina_app.utils import calcular_nomina_empleado_basico as calcular_nomina_empleado




def inicio(request):
    empleados_activos = Empleado.objects.filter(activo=True)
    total_nomina_estimada = sum(
        (empleado.sueldo_diario or 0) * 15
        for empleado in empleados_activos
    )
    
    periodo_actual = Periodo.objects.filter(activo=True).order_by('-fecha_inicio').first()
    periodo_nombre = f"QNA {periodo_actual.numero}" if periodo_actual else "QNA Actual"

    context = {
        'total_empresas': Empresa.objects.filter(activa=True).count(),
        'total_empleados': empleados_activos.count(),
        'total_tipos_incidencia': TipoIncidencia.objects.count(),
        'total_incidencias': Incidencia.objects.count(),
        'total_periodos': Periodo.objects.count(),
        'total_nomina_estimada': total_nomina_estimada,
        'periodo_actual': periodo_nombre,
    }
    return render(request, 'nomina_app/inicio.html', context)

# ============================================================================
# GESTIÓN DE EMPRESAS
# ============================================================================

def lista_empresas(request):
    empresas = Empresa.objects.all().order_by('nombre')
    return render(request, 'nomina_app/lista_empresas.html', {'empresas': empresas})

def nueva_empresa(request):
    if request.method == 'POST':
        form = EmpresaForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('lista_empresas')
    else:
        form = EmpresaForm()
    return render(request, 'nomina_app/empresa_form.html', {'form': form})

def editar_empresa(request, empresa_id):
    empresa = get_object_or_404(Empresa, id=empresa_id)
    if request.method == 'POST':
        form = EmpresaForm(request.POST, instance=empresa)
        if form.is_valid():
            form.save()
            return redirect('lista_empresas')
    else:
        form = EmpresaForm(instance=empresa)
    return render(request, 'nomina_app/empresa_form.html', {'form': form, 'editar': True})

def eliminar_empresa(request, empresa_id):
    empresa = get_object_or_404(Empresa, id=empresa_id)
    if request.method == 'POST':
        if empresa.empleados.exists():
            empresa.activa = False
            empresa.save()
        else:
            empresa.delete()
        return redirect('lista_empresas')
    return render(request, 'nomina_app/confirmar_eliminacion.html', {
        'objeto': empresa, 
        'tipo': 'empresa',
        'tiene_dependencias': empresa.empleados.exists()
    })

# EMPLEADOS
def lista_empleados(request):
    empleados = Empleado.objects.all().order_by('empresa__nombre', 'numero_empleado')
    return render(request, 'nomina_app/lista_empleados.html', {'empleados': empleados})

def nuevo_empleado(request):
    if request.method == 'POST':
        form = EmpleadoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('lista_empleados')
    else:
        form = EmpleadoForm()
    return render(request, 'nomina_app/empleado_form.html', {'form': form})

def editar_empleado(request, empleado_id):
    empleado = get_object_or_404(Empleado, id=empleado_id)
    if request.method == 'POST':
        form = EmpleadoForm(request.POST, instance=empleado)
        if form.is_valid():
            form.save()
            return redirect('lista_empleados')
    else:
        form = EmpleadoForm(instance=empleado)
    return render(request, 'nomina_app/empleado_form.html', {'form': form, 'editar': True})

def eliminar_empleado(request, empleado_id):
    empleado = get_object_or_404(Empleado, id=empleado_id)
    if request.method == 'POST':
        empleado.delete()
        return redirect('lista_empleados')
    return render(request, 'nomina_app/confirmar_eliminacion.html', {
        'objeto': empleado, 
        'tipo': 'empleado',
        'tiene_dependencias': False
    })

# TIPOS DE INCIDENCIA
def lista_tipos_incidencia(request):
    tipos = TipoIncidencia.objects.all()
    return render(request, 'nomina_app/lista_tipos_incidencia.html', {'tipos': tipos})

def nuevo_tipo_incidencia(request):
    if request.method == 'POST':
        form = TipoIncidenciaForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tipo de incidencia creado correctamente.')
            return redirect('lista_tipos_incidencia')
        else:
            messages.error(request, 'Error en el formulario. Verifica los datos.')
    else:
        form = TipoIncidenciaForm()
    
    return render(request, 'nomina_app/tipo_incidencia_form.html', {'form': form})

def editar_tipo_incidencia(request, tipo_id):
    tipo = get_object_or_404(TipoIncidencia, id=tipo_id)
    if request.method == 'POST':
        form = TipoIncidenciaForm(request.POST, instance=tipo)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tipo de incidencia actualizado correctamente.')
            return redirect('lista_tipos_incidencia')
        else:
            messages.error(request, 'Error en el formulario. Verifica los datos.')
    else:
        form = TipoIncidenciaForm(instance=tipo)
    
    return render(request, 'nomina_app/tipo_incidencia_form.html', {'form': form, 'editar': True})

def eliminar_tipo_incidencia(request, tipo_id):
    tipo = get_object_or_404(TipoIncidencia, id=tipo_id)
    
    if request.method == 'POST':
        if tipo.incidencia_set.exists():
            messages.error(request, f'No se puede eliminar "{tipo.nombre}" porque tiene incidencias asignadas.')
        else:
            tipo.delete()
            messages.success(request, f'Tipo de incidencia "{tipo.nombre}" eliminado correctamente.')
        return redirect('lista_tipos_incidencia')
    
    return render(request, 'nomina_app/confirmar_eliminacion.html', {
        'objeto': tipo, 
        'tipo': 'tipo de incidencia',
        'tiene_dependencias': tipo.incidencia_set.exists()
    })

# ASIGNACIÓN DE INCIDENCIAS
def lista_incidencias(request):
    incidencias = Incidencia.objects.all().order_by('-fecha')
    return render(request, 'nomina_app/lista_incidencias.html', {'incidencias': incidencias})

def nueva_incidencia(request):
    empresa_id = request.GET.get('empresa')
    empresas = Empresa.objects.filter(activa=True)

    if request.method == 'POST':
        form = IncidenciaForm(request.POST, empresa_id=empresa_id)
        if form.is_valid():
            incidencia = form.save()
            messages.success(request, 'Incidencia guardada correctamente.')
            return redirect('lista_incidencias')
        else:
            messages.error(request, 'Error al guardar la incidencia.')
    else:
        form = IncidenciaForm(empresa_id=empresa_id)

    return render(request, 'nomina_app/incidencia_form.html', {
        'form': form,
        'empresas': empresas,
        'empresa_id': empresa_id,
    })

def editar_incidencia(request, incidencia_id):
    incidencia = get_object_or_404(Incidencia, id=incidencia_id)
    empresa_id = incidencia.empleado.empresa.id if incidencia.empleado else None
    
    if request.method == 'POST':
        form = IncidenciaForm(request.POST, instance=incidencia, empresa_id=empresa_id)
        if form.is_valid():
            form.save()
            messages.success(request, 'Incidencia actualizada correctamente.')
            return redirect('lista_incidencias')
    else:
        form = IncidenciaForm(instance=incidencia, empresa_id=empresa_id)
    
    empresas = Empresa.objects.filter(activa=True)
    return render(request, 'nomina_app/incidencia_form.html', {
        'form': form, 
        'editar': True,
        'empresas': empresas,
        'empresa_id': empresa_id
    })

def eliminar_incidencia(request, incidencia_id):
    incidencia = get_object_or_404(Incidencia, id=incidencia_id)
    
    if request.method == 'POST':
        incidencia.delete()
        messages.success(request, 'Incidencia eliminada correctamente.')
        return redirect('lista_incidencias')
    
    return render(request, 'nomina_app/confirmar_eliminacion.html', {
        'objeto': incidencia, 
        'tipo': 'incidencia',
        'tiene_dependencias': False
    })

# PERIODOS
def lista_periodos(request):
    periodos = Periodo.objects.all().order_by('-fecha_inicio')
    return render(request, 'nomina_app/lista_periodos.html', {'periodos': periodos})

def nuevo_periodo(request):
    if request.method == 'POST':
        form = PeriodoForm(request.POST)
        if form.is_valid():
            periodo = form.save()
            return redirect('lista_periodos')
    else:
        form = PeriodoForm()
    return render(request, 'nomina_app/periodo_form.html', {'form': form})

def editar_periodo(request, periodo_id):
    periodo = get_object_or_404(Periodo, id=periodo_id)
    if request.method == 'POST':
        form = PeriodoForm(request.POST, instance=periodo)
        if form.is_valid():
            form.save()
            return redirect('lista_periodos')
    else:
        form = PeriodoForm(instance=periodo)
    return render(request, 'nomina_app/periodo_form.html', {'form': form, 'editar': True})

# API para filtros
def api_empleados_por_empresa(request, empresa_id):
    empleados = Empleado.objects.filter(empresa_id=empresa_id, activo=True).order_by('nombre')
    data = [{'id': emp.id, 'nombre': f"{emp.numero_empleado} - {emp.nombre}"} for emp in empleados]
    return JsonResponse(data, safe=False)

def api_periodos_por_empresa(request, empresa_id):
    periodos = Periodo.objects.filter(empresa_id=empresa_id).order_by('-fecha_inicio')
    data = [{'id': per.id, 'nombre': str(per)} for per in periodos]
    return JsonResponse(data, safe=False)

# ============================================================================
# CÁLCULOS DE NÓMINA - VERSIÓN UNIFICADA Y CORREGIDA
# ============================================================================

def calcular_isr(sueldo_quincenal):
    """Calcula ISR según tablas vigentes - VERSIÓN CORREGIDA"""
    try:
        # Convertir a sueldo mensual para el cálculo
        sueldo_mensual = float(sueldo_quincenal) * 2
        
        # Tabla ISR 2024 (simplificada para ejemplo)
        if sueldo_mensual <= 10000:
            return 0
        elif sueldo_mensual <= 20000:
            return (sueldo_mensual - 10000) * 0.15 / 2  # Dividir entre 2 para quincena
        elif sueldo_mensual <= 35000:
            return (1500 + (sueldo_mensual - 20000) * 0.20) / 2
        elif sueldo_mensual <= 50000:
            return (4500 + (sueldo_mensual - 35000) * 0.25) / 2
        elif sueldo_mensual <= 75000:
            return (8250 + (sueldo_mensual - 50000) * 0.30) / 2
        else:
            return (15750 + (sueldo_mensual - 75000) * 0.35) / 2
    except:
        return 0

def calcular_imss(sdi, dias_trabajados):
    """Calcula cuotas IMSS - VERSIÓN CORREGIDA Y SIMPLIFICADA"""
    try:
        sdi_float = float(sdi)
        
        # Cuotas IMSS básicas (valores más realistas)
        # Enfermedad y maternidad: 1.75%
        enfermedad_maternidad = sdi_float * 0.0175 * dias_trabajados
        
        # Invalidez y vida: 1.125% 
        invalidez_vida = sdi_float * 0.01125 * dias_trabajados
        
        # Guarderías: 1%
        guarderias = sdi_float * 0.01 * dias_trabajados
        
        # Retiro: 2%
        retiro = sdi_float * 0.02 * dias_trabajados
        
        # Cesantía y vejez: 3.150%
        cesantia_vejez = sdi_float * 0.0315 * dias_trabajados
        
        total_imss = enfermedad_maternidad + invalidez_vida + guarderias + retiro + cesantia_vejez
        return total_imss
    except:
        return 0

def calcular_sar(sdi, dias_trabajados):
    """Calcula aportaciones SAR - VERSIÓN CORREGIDA"""
    try:
        sdi_float = float(sdi)
        # Aportación SAR típica: 2%
        return sdi_float * 0.02 * dias_trabajados
    except:
        return 0

def obtener_periodo_empleado(empleado, periodo_nombre):
    """Obtiene el periodo para un empleado - VERSIÓN MEJORADA"""
    try:
        print(f"🔍 Buscando periodo: '{periodo_nombre}' para empleado: {empleado.nombre}")
        
        # Extraer el número del periodo (ej: "QNA 18" -> "18")
        if "QNA" in periodo_nombre.upper():
            numero_periodo = periodo_nombre.upper().replace("QNA", "").strip()
        else:
            numero_periodo = periodo_nombre.strip()
        
        print(f"🔍 Número de periodo extraído: '{numero_periodo}'")
        
        # Buscar el periodo en la base de datos
        try:
            periodo_obj = Periodo.objects.get(
                empresa=empleado.empresa, 
                numero=numero_periodo, 
                tipo='QUINCENA'
            )
            dias_periodo = periodo_obj.dias_laborables()
            print(f"✅ Periodo encontrado: {periodo_obj}, Días: {dias_periodo}")
            return periodo_obj, dias_periodo
            
        except Periodo.DoesNotExist:
            print(f"⚠️  Periodo '{numero_periodo}' no encontrado para empresa {empleado.empresa.nombre}")
            
            # Buscar cualquier periodo activo de la empresa
            periodos_empresa = Periodo.objects.filter(
                empresa=empleado.empresa, 
                activo=True,
                tipo='QUINCENA'
            ).order_by('-fecha_inicio')
            
            if periodos_empresa.exists():
                periodo_obj = periodos_empresa.first()
                dias_periodo = periodo_obj.dias_laborables()
                print(f"🔄 Usando periodo activo más reciente: {periodo_obj}")
                return periodo_obj, dias_periodo
            else:
                print(f"⚠️  No hay periodos activos, usando 15 días por defecto")
                return None, 15
                
    except Exception as e:
        print(f"❌ Error buscando periodo: {str(e)}")
        return None, 15
    

def procesar_incidencias(incidencias_empleado, sueldo_diario, dias_periodo):
    """Procesa todas las incidencias y devuelve los resultados consolidados"""
    resultado = {
        'dias_falta': Decimal('0'),
        'percepciones_extra': Decimal('0'),
        'deducciones_extra': Decimal('0'),
        'descuento_faltas': Decimal('0'),
        'descuento_retardos': Decimal('0'),
        'horas_extra': Decimal('0'),
        'bonos': Decimal('0'),
        'comisiones': Decimal('0'),
        'prestamos': Decimal('0'),
        'isr_adicional': Decimal('0'),
        'infonavit_incidencia': Decimal('0')
    }
    
    for incidencia in incidencias_empleado:
        tipo_incidencia = incidencia.tipo_incidencia
        valor = incidencia.valor or Decimal('0')
        tipo = tipo_incidencia.tipo.upper()
        tipo_valor = tipo_incidencia.tipo_valor
        
        print(f"  📝 Procesando incidencia: {tipo} - {tipo_incidencia.nombre} - Valor: {valor} - Tipo: {tipo_valor}")
        
        # CALCULAR MONTO REAL SEGÚN TIPO DE VALOR
        monto_real = Decimal('0')
        
        if tipo_valor == 'DIAS':
            monto_real = valor * sueldo_diario
            print(f"    ➡️  Conversión días a monto: {valor} días × ${sueldo_diario} = ${monto_real}")
        elif tipo_valor == 'HORAS':
            valor_hora = sueldo_diario / Decimal('8')
            monto_real = valor * valor_hora
            print(f"    ➡️  Conversión horas a monto: {valor} horas × ${valor_hora}/hora = ${monto_real}")
        elif tipo_valor == 'MONTO':
            monto_real = valor
            print(f"    ➡️  Monto directo: ${monto_real}")
        elif tipo_valor == 'PORCENTAJE':
            base_calculo = sueldo_diario * Decimal(str(dias_periodo))
            monto_real = base_calculo * (valor / Decimal('100'))
            print(f"    ➡️  Conversión porcentaje: {valor}% de ${base_calculo} = ${monto_real}")
        else:
            monto_real = valor
            print(f"    ➡️  Valor por defecto: ${monto_real}")
        
        # CLASIFICAR INCIDENCIAS POR TIPO
        if tipo == 'FALTA':
            resultado['dias_falta'] += valor
            resultado['descuento_faltas'] += monto_real
            print(f"    ❌ Falta: {valor} días, descuento: ${monto_real:.2f}")
            
        elif tipo == 'RETARDO':
            resultado['descuento_retardos'] += monto_real
            print(f"    ⏰ Retardo: ${monto_real:.2f}")
            
        elif tipo == 'HORA_EXTRA':
            resultado['horas_extra'] += monto_real
            resultado['percepciones_extra'] += monto_real
            print(f"    ⏱️  Hora extra: ${monto_real:.2f}")
            
        elif tipo == 'BONO':
            resultado['bonos'] += monto_real
            resultado['percepciones_extra'] += monto_real
            print(f"    🎁 Bono: ${monto_real:.2f}")
            
        elif tipo == 'COMISION':
            resultado['comisiones'] += monto_real
            resultado['percepciones_extra'] += monto_real
            print(f"    💼 Comisión: ${monto_real:.2f}")
            
        elif tipo == 'ISR':
            resultado['isr_adicional'] += monto_real
            print(f"    🏛️  ISR adicional: ${monto_real:.2f}")
            
        elif tipo == 'INFONAVIT':
            resultado['infonavit_incidencia'] += monto_real
            print(f"    🏠 Infonavit por incidencia: ${monto_real:.2f}")
            
        elif tipo == 'PRESTAMO':
            resultado['prestamos'] += monto_real
            print(f"    💳 Préstamo: ${monto_real:.2f}")
            
        elif tipo == 'OTRO':
            if tipo_incidencia.afecta_sueldo:
                resultado['deducciones_extra'] += monto_real
                print(f"    📊 Otra deducción: ${monto_real:.2f}")
            else:
                resultado['percepciones_extra'] += monto_real
                print(f"    📈 Otra percepción: ${monto_real:.2f}")
    
    return resultado

def calcular_deducciones_fijas(sdi, dias_trabajados, total_percepciones, empleado, isr_adicional=0, infonavit_incidencia=0):
    """Calcula todas las deducciones fijas de manera centralizada"""
    try:
        # ISR - cálculo automático + incidencias
        isr_automatico = Decimal(str(calcular_isr(float(total_percepciones))))
        isr_calculado = isr_automatico + Decimal(str(isr_adicional))
        
        # IMSS automático
        imss_calculado = Decimal(str(calcular_imss(sdi, dias_trabajados)))
        
        # SAR automático
        sar_calculado = Decimal(str(calcular_sar(sdi, dias_trabajados)))
        
        # INFONAVIT - LÓGICA CORREGIDA
        infonavit_calculado = Decimal('0')
        if empleado.tiene_infonavit:
            # PRIORIDAD 1: Incidencias de Infonavit
            if infonavit_incidencia > 0:
                infonavit_calculado = Decimal(str(infonavit_incidencia))
            # PRIORIDAD 2: Descuento configurado en el empleado
            elif empleado.descuento_infonavit and empleado.descuento_infonavit > 0:
                infonavit_calculado = empleado.descuento_infonavit
        
        return {
            'isr': isr_calculado,
            'imss': imss_calculado,
            'sar': sar_calculado,
            'infonavit': infonavit_calculado,
            'isr_automatico': isr_automatico
        }
    except Exception as e:
        print(f"❌ Error calculando deducciones fijas: {str(e)}")
        return {
            'isr': Decimal('0'), 
            'imss': Decimal('0'), 
            'sar': Decimal('0'), 
            'infonavit': Decimal('0'),
            'isr_automatico': Decimal('0')
        }

def calcular_nomina_empleado(empleado, periodo_nombre):
    """
    Versión mejorada:
     - toma en cuenta incidencias tipo FALTA con:
       * fecha_inicio/fecha_fin (corridos)
       * dias_varios (lista '4,6,9')
       * o fecha simple / valor fallback
     - devuelve 'dias_falta' y 'descuento_faltas' en el dict
    """
    try:
        periodo_nombre = (periodo_nombre or "").strip().upper()
        # Determinar tipo periodo y numero si necesitas (ej: Q18, S19)
        # extraer números para buscar periodo en DB (si aplica)
        numero_periodo = ''.join(ch for ch in periodo_nombre if ch.isdigit())
        tipo_periodo = 'QUINCENA' if periodo_nombre.startswith('Q') else 'SEMANA'

        # Buscar periodo_obj; si no existe -> usar dias por defecto
        periodo_obj = None
        dias_periodo = 15 if tipo_periodo == 'QUINCENA' else 7
        try:
            if numero_periodo:
                periodo_obj = Periodo.objects.get(empresa=empleado.empresa, numero=numero_periodo, tipo=tipo_periodo)
                dias_periodo = periodo_obj.dias_laborables()
        except Periodo.DoesNotExist:
            periodo_obj = None

        # Obtener incidencias relevantes: si hay periodo_obj, filtrar por él, si no traer las del empleado
        if periodo_obj:
            incidencias_empleado = Incidencia.objects.filter(empleado=empleado, periodo=periodo_obj)
        else:
            # si no hay periodo, consideramos todas las incidencias recientes del empleado (o none)
            incidencias_empleado = Incidencia.objects.filter(empleado=empleado)

        # Convertir valores base
        try:
            sueldo_diario = Decimal(str(empleado.sueldo_diario or 0))
        except (InvalidOperation, TypeError):
            sueldo_diario = Decimal('0')

        try:
            sdi = Decimal(str(empleado.sdi if empleado.sdi not in [None, ''] else empleado.sueldo_diario or 0))
        except (InvalidOperation, TypeError):
            sdi = sueldo_diario

        # Inicializar acumuladores por empleado
        dias_falta_total = Decimal('0')
        descuento_faltas = Decimal('0')
        bonos = Decimal('0')
        horas_extra = Decimal('0')
        comisiones = Decimal('0')
        prima_vacacional = Decimal('0')
        prima_dominical = Decimal('0')
        descuento_retardos = Decimal('0')

        tiene_infonavit = False

        # Procesar incidencias
        for inc in incidencias_empleado:
            tipo = (inc.tipo_incidencia.tipo or '').upper()
            # obtener valor decimal
            try:
                valor = Decimal(str(inc.valor or 0))
            except:
                valor = Decimal('0')

            # Faltas: tres posibilidades
            if tipo == 'FALTA':
                # 1) dias_varios: "4,6,9" -> contar entradas no vacías
                if inc.dias_varios:
                    parts = [p.strip() for p in inc.dias_varios.split(',') if p.strip()]
                    dias_count = Decimal(len(parts))
                    dias_falta_total += dias_count
                    descuento_faltas += sueldo_diario * dias_count
                # 2) rango fecha_inicio - fecha_fin
                elif inc.fecha_inicio and inc.fecha_fin:
                    days_inclusive = (inc.fecha_fin - inc.fecha_inicio).days + 1
                    dias_count = Decimal(days_inclusive if days_inclusive > 0 else 0)
                    dias_falta_total += dias_count
                    descuento_faltas += sueldo_diario * dias_count
                # 3) fecha única o valor (valor indica número de días)
                elif inc.fecha:
                    dias_falta_total += Decimal('1')
                    descuento_faltas += sueldo_diario * Decimal('1')
                elif valor and valor > 0:
                    dias_falta_total += valor
                    descuento_faltas += sueldo_diario * valor
                else:
                    # si no hay info suficiente, ignoramos esa incidencia (o podrías registrar alerta)
                    continue

            elif tipo == 'RETARDO':
                # asumimos valor en minutos; convertimos a horas y restamos por hora trabajada
                try:
                    horas = valor / Decimal('60')
                except:
                    horas = Decimal('0')
                descuento_retardos += (sueldo_diario / Decimal('8')) * horas

            elif tipo == 'BONO':
                bonos += valor
            elif tipo == 'HORA_EXTRA':
                horas_extra += valor
            elif tipo == 'COMISION':
                comisiones += valor
            elif tipo == 'PRIMA_VACACIONAL':
                prima_vacacional += valor
            elif tipo == 'PRIMA_DOMINICAL':
                prima_dominical += valor
            elif tipo == 'INFONAVIT':
                # marcar la existencia; el monto lo calculamos según tu regla (o usar valor)
                tiene_infonavit = True
            else:
                # otros tipos: puedes ampliar reglas aquí
                pass

        # Recalcular días trabajados
        dias_trabajados = max(Decimal(dias_periodo), Decimal('0')) - dias_falta_total
        if dias_trabajados < 0:
            dias_trabajados = Decimal('0')

        sueldo_base = sueldo_diario * dias_trabajados

        # Cálculos de deducciones (usa tus reglas; estos son formatos simplificados)
        def calc_isr_mensual(base_mensual):
            bm = Decimal(base_mensual)
            if bm <= Decimal('10000'):
                return Decimal('0')
            if bm <= Decimal('20000'):
                return (bm - Decimal('10000')) * Decimal('0.15')
            if bm <= Decimal('30000'):
                return Decimal('1500') + (bm - Decimal('20000')) * Decimal('0.20')
            if bm <= Decimal('50000'):
                return Decimal('3500') + (bm - Decimal('30000')) * Decimal('0.25')
            return Decimal('8500') + (bm - Decimal('50000')) * Decimal('0.30')

        def calc_imss(sdi_val, dias):
            # factor ejemplo — ajusta según tus reglas
            return (sdi_val * Decimal('0.0385')) * dias

        def calc_infonavit(sdi_val, dias):
            return (sdi_val * Decimal('0.05')) * dias

        def calc_sar(sdi_val, dias):
            return (sdi_val * Decimal('0.02')) * dias

        sueldo_mensual = sueldo_diario * Decimal('30')
        isr = (calc_isr_mensual(sueldo_mensual) / Decimal('2'))  # quincenal
        imss = calc_imss(sdi, dias_trabajados)
        sar = calc_sar(sdi, dias_trabajados)
        infonavit = calc_infonavit(sdi, dias_trabajados) if tiene_infonavit else Decimal('0')

        total_percepciones = (sueldo_base + bonos + horas_extra + comisiones + prima_vacacional + prima_dominical)
        total_deducciones = (descuento_faltas + descuento_retardos + isr + imss + infonavit + sar)
        neto_pagar = total_percepciones - total_deducciones

        # Devolver campos que el frontend espera:
        return {
            'id_empleado': empleado.numero_empleado,
            'nombre': empleado.nombre,
            'puesto': empleado.puesto or '',
            'departamento': empleado.departamento or '',
            'empresa': empleado.empresa.nombre if empleado.empresa else '',
            'sueldo_diario': float(sueldo_diario),
            'dias_trabajados': float(dias_trabajados),
            'sueldo_base': float(sueldo_base),
            'horas_extra': float(horas_extra),
            'bonos': float(bonos),
            'comisiones': float(comisiones),
            'total_percepciones': float(total_percepciones),
            'dias_falta': float(dias_falta_total),
            'descuento_faltas': float(descuento_faltas),
            'isr': float(isr),
            'imss': float(imss),
            'sar': float(sar),
            'infonavit': float(infonavit),
            'total_deducciones': float(total_deducciones),
            'neto_pagar': float(neto_pagar),
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        # Si hay error devolver ceros para no romper la UI
        return {
            'id_empleado': getattr(empleado, 'numero_empleado', ''),
            'nombre': getattr(empleado, 'nombre', ''),
            'puesto': getattr(empleado, 'puesto', ''),
            'departamento': getattr(empleado, 'departamento', ''),
            'empresa': getattr(getattr(empleado, 'empresa', None), 'nombre', ''),
            'sueldo_diario': 0,
            'dias_trabajados': 0,
            'sueldo_base': 0,
            'horas_extra': 0,
            'bonos': 0,
            'comisiones': 0,
            'total_percepciones': 0,
            'dias_falta': 0,
            'descuento_faltas': 0,
            'isr': 0,
            'imss': 0,
            'sar': 0,
            'infonavit': 0,
            'total_deducciones': 0,
            'neto_pagar': 0,
        }


   #==========================================================================================================================    



def api_nomina_data(request):
    """API que devuelve datos de nómina incluyendo incidencias reales"""
    try:
        periodo = request.GET.get('periodo', 'Q18')
        empresa_id = request.GET.get('empresa', '')
        departamento = request.GET.get('departamento', '')
        puesto = request.GET.get('puesto', '')

        empleados = Empleado.objects.filter(activo=True)

        if empresa_id:
            empleados = empleados.filter(empresa_id=empresa_id)
        if departamento:
            empleados = empleados.filter(departamento__icontains=departamento)
        if puesto:
            empleados = empleados.filter(puesto__icontains=puesto)

        datos_nomina = []
        for empleado in empleados:
            datos_empleado = calcular_nomina_empleado(empleado, periodo)
            if datos_empleado:
                datos_nomina.append(datos_empleado)

        # Totales generales
        total_general = sum(e['neto_pagar'] for e in datos_nomina)
        total_percepciones = sum(e['total_percepciones'] for e in datos_nomina)
        total_deducciones = sum(e['total_deducciones'] for e in datos_nomina)

        response = {
            'success': True,
            'periodo': periodo,
            'empresa_id': empresa_id,
            'datos': datos_nomina,
            'total_general': round(total_general, 2),
            'total_percepciones': round(total_percepciones, 2),
            'total_deducciones': round(total_deducciones, 2),
            'total_empleados': len(datos_nomina),
        }

        return JsonResponse(response)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e),
            'datos': [],
        })


@csrf_exempt
def descargar_excel(request):
    """Genera Excel de nómina - VERSIÓN SIMPLIFICADA"""
    try:
        periodo = request.GET.get('periodo', 'QNA 18')
        empresa_id = request.GET.get('empresa_id', '')
        
        # Obtener empleados
        empleados = Empleado.objects.filter(activo=True)
        if empresa_id:
            empleados = empleados.filter(empresa_id=empresa_id)
            
        datos_nomina = []
        for empleado in empleados:
            datos = calcular_nomina_empleado(empleado, periodo)
            datos_nomina.append(datos)
        
        wb = Workbook()
        ws = wb.active
        ws.title = f"Nómina {periodo}"
        
        # Estilos
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        center_align = Alignment(horizontal='center')
        right_align = Alignment(horizontal='right')
        
        # Encabezados
        headers = [
            'ID Empleado', 'Nombre', 'Empresa', 'Puesto', 'Departamento',
            'Sueldo Diario', 'Días Trabajados', 'Días Falta', 'Sueldo Base',
            'Horas Extra', 'Bonos', 'Comisiones', 'Total Percepciones',
            'Descuento Faltas', 'Descuento Retardos', 'ISR', 'IMSS', 'SAR',
            'Infonavit', 'Préstamos', 'Otras Deducciones', 'Total Deducciones', 'Neto a Pagar'
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
        
        # Datos
        for row, empleado in enumerate(datos_nomina, 2):
            ws.cell(row=row, column=1, value=empleado.get('id_empleado', ''))
            ws.cell(row=row, column=2, value=empleado.get('nombre', ''))
            ws.cell(row=row, column=3, value=empleado.get('empresa', ''))
            ws.cell(row=row, column=4, value=empleado.get('puesto', ''))
            ws.cell(row=row, column=5, value=empleado.get('departamento', ''))
            
            # Valores monetarios
            monetary_columns = [6, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]
            for col_idx, col_key in zip(
                monetary_columns,
                ['sueldo_diario', 'sueldo_base', 'horas_extra', 'bonos', 'comisiones', 
                 'total_percepciones', 'descuento_faltas', 'descuento_retardos', 'isr', 
                 'imss', 'sar', 'infonavit', 'prestamos', 'deducciones_extra', 
                 'total_deducciones', 'neto_pagar']
            ):
                value = empleado.get(col_key, 0)
                cell = ws.cell(row=row, column=col_idx, value=float(value))
                cell.number_format = '"$"#,##0.00'
                cell.alignment = right_align
            
            # Días trabajados y faltas
            ws.cell(row=row, column=7, value=empleado.get('dias_trabajados', 0)).alignment = center_align
            ws.cell(row=row, column=8, value=empleado.get('dias_falta', 0)).alignment = center_align
        
        # Ajustar anchos de columnas
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="nomina_{periodo}.xlsx"'
        
        wb.save(response)
        return response
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': f'Error al generar Excel: {str(e)}'
        })

def vista_nomina_personalizable(request):
    """Vista principal de nómina personalizable"""
    empresas = Empresa.objects.filter(activa=True)
    
    # Obtener todos los periodos de todas las empresas
    periodos = Periodo.objects.filter(tipo='QUINCENA').order_by('-fecha_inicio')
    
    # Crear una lista única de periodos en formato "QNA {numero}"
    periodos_set = set()
    quincenas = []
    
    for periodo in periodos:
        formato_periodo = f"{periodo.numero}"
        if formato_periodo not in periodos_set:
            periodos_set.add(formato_periodo)
            quincenas.append(formato_periodo)
    
    # Si no hay periodos, usar valores por defecto
    if not quincenas:
        quincenas = ['Q18', 'Q19', 'Q20']
    else:
        # Ordenar por número de quincena
        #quincenas.sort(key=lambda x: int(x.split()[-1]))
        import re
        quincenas.sort(key=lambda x: int(re.search(r'\d+', x).group()) if re.search(r'\d+', x) else 0)

    
    context = {
        'empresas': empresas,
        'quincenas': quincenas
    }
    return render(request, 'nomina_app/nomina_personalizable.html', context)

def nomina_simple(request):
    """Vista de nómina simple (ejemplo)"""
    empleados = [
        {
            'id': '0016307',
            'nombre': 'Aguilar Rivera José',
            'puesto': 'Analista Financiero',
            'departamento': 'Finanzas',
            'sueldo_diario': 278.80,
            'dias': 15,
            'sueldo_base': 4182.00,
            'horas_extra': 0,
            'bono': 0,
            'comisiones': 0,
            'percepciones': 4182.00,
            'faltas': 0,
            'isr': 168.94,
            'imss': 213.41,
            'infonavit': 0,
            'deducciones': 388.35,
            'neto': 3793.65
        }
    ]
    
    return render(request, 'nomina_app/nomina_simple.html', {'empleados': empleados})