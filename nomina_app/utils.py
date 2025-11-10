# nomina_app/utils.py
from decimal import Decimal, ROUND_HALF_UP
from datetime import timedelta

# ============================================================
# TABLAS Y CONFIGURACIÓN
# ============================================================

# Tabla ISR mensual (SAT)
# Valores de ejemplo, deben actualizarse con los oficiales del año actual.
ISR_BRACKETS = [
    (0, 644.58, 0.00, 1.92),
    (644.59, 5470.92, 12.38, 6.40),
    (5470.93, 9614.66, 321.26, 10.88),
    (9614.67, 11176.62, 772.10, 16.00),
    (11176.63, 13381.47, 1022.01, 17.92),
    (13381.48, 26988.50, 1417.12, 21.36),
    (26988.51, 42537.58, 4323.58, 23.52),
    (42537.59, 81211.25, 7980.73, 30.00),
    (81211.26, 108281.67, 19582.83, 32.00),
    (108281.68, 324845.01, 28245.36, 34.00),
    (324845.02, Decimal("999999999"), 101876.90, 35.00),
]

# Factores para ajustar el ISR mensual a quincenal o semanal
PERIOD_FACTOR = {
    "QUINCENA": Decimal("2.0"),        # 2 quincenas por mes
    "SEMANAL": Decimal("4.3333333"),   # ~52 semanas / 12 meses
}

# Porcentajes aproximados IMSS
IMSS_COMPONENTS = {
    "enfermedad_maternidad": Decimal("0.0085"),
    "invalidez_vida": Decimal("0.01125"),
    "guarderias": Decimal("0.01"),
    "retiro": Decimal("0.02"),
    "cesantia_vejez": Decimal("0.0315"),
}

SAR_PERCENT = Decimal("0.02")


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def _to_decimal(v):
    try:
        return Decimal(str(v))
    except Exception:
        return Decimal("0")


def _round(v):
    return Decimal(v).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ============================================================
# FUNCIONES DE CÁLCULO
# ============================================================

def calcular_isr_por_periodo(sueldo_periodico, periodo_tipo="QUINCENA"):
    """
    Calcula el ISR según las tablas mensuales, ajustado por tipo de periodo.
    """
    try:
        sueldo_periodico = _to_decimal(sueldo_periodico)
        factor = PERIOD_FACTOR.get(periodo_tipo.upper(), Decimal("2"))
        sueldo_mensual = sueldo_periodico * factor

        isr_mensual = Decimal("0")
        for lim_inf, lim_sup, cuota_fija, porc_excedente in ISR_BRACKETS:
            if lim_inf <= sueldo_mensual <= lim_sup:
                excedente = sueldo_mensual - Decimal(lim_inf)
                isr_mensual = Decimal(cuota_fija) + (excedente * Decimal(porc_excedente) / Decimal("100"))
                break

        # Convertir ISR mensual al del periodo
        isr_periodo = isr_mensual / factor
        return _round(isr_periodo)
    except Exception as e:
        print("Error en calcular_isr_por_periodo:", e)
        return Decimal("0")


def calcular_imss(sdi, dias_trabajados, periodo_tipo="QUINCENA"):
    """
    Calcula una estimación del IMSS obrero según SDI y días trabajados.
    """
    try:
        sdi = _to_decimal(sdi)
        dias = _to_decimal(dias_trabajados)
        total = Decimal("0")
        for comp, pct in IMSS_COMPONENTS.items():
            total += (sdi * pct) * dias
        return _round(total)
    except Exception as e:
        print("Error en calcular_imss:", e)
        return Decimal("0")


def calcular_sar(sdi, dias_trabajados):
    try:
        sdi = _to_decimal(sdi)
        dias = _to_decimal(dias_trabajados)
        total = (sdi * SAR_PERCENT) * dias
        return _round(total)
    except Exception as e:
        print("Error en calcular_sar:", e)
        return Decimal("0")


def calcular_infonavit_por_incidencia(empleado, incidencias_total, dias_trabajados):
    try:
        inc = _to_decimal(incidencias_total)
        if inc > 0:
            return _round(inc)
        desc = getattr(empleado, "descuento_infonavit", None)
        if desc:
            return _round(desc)
        return Decimal("0")
    except Exception:
        return Decimal("0")


# ============================================================
# CÁLCULO PRINCIPAL DE NÓMINA POR EMPLEADO
# ============================================================

def calcular_nomina_empleado_basico(empleado, periodo_tipo="QUINCENA", dias_periodo=15, incidencias_list=None):
    """
    Calcula la nómina de un empleado ajustando ISR/IMSS según tipo de periodo.
    """
    try:
        sueldo_diario = _to_decimal(getattr(empleado, "sueldo_diario", 0))
        sdi = _to_decimal(getattr(empleado, "sdi", sueldo_diario))
        dias_periodo = _to_decimal(dias_periodo)

        dias_falta = Decimal("0")
        bonos = Decimal("0")
        comisiones = Decimal("0")
        prestamos = Decimal("0")
        otras_deducciones = Decimal("0")

        # Procesar incidencias
        if incidencias_list:
            for inc in incidencias_list:
                tipo = str(inc.get("tipo", "")).upper()
                valor = _to_decimal(inc.get("valor", 0))
                tipo_valor = inc.get("tipo_valor", "MONTO")

                if tipo_valor == "DIAS":
                    monto_real = valor * sueldo_diario
                elif tipo_valor == "HORAS":
                    monto_real = (sueldo_diario / Decimal("8")) * valor
                else:
                    monto_real = valor

                if tipo in ("FALTA", "FALTA INJUSTIFICADA", "FALTA JUSTIFICADA"):
                    dias_falta += valor
                elif tipo in ("BONO",):
                    bonos += monto_real
                elif tipo in ("COMISION",):
                    comisiones += monto_real
                elif tipo in ("PRESTAMO",):
                    prestamos += monto_real
                    otras_deducciones += monto_real
                else:
                    otras_deducciones += monto_real

        # Días trabajados
        dias_trabajados = max(dias_periodo - dias_falta, Decimal("0"))
        sueldo_base = sueldo_diario * dias_trabajados
        total_percepciones = sueldo_base + bonos + comisiones

        # Deducciones
        isr = calcular_isr_por_periodo(total_percepciones, periodo_tipo)
        imss = calcular_imss(sdi, dias_trabajados, periodo_tipo)
        sar = calcular_sar(sdi, dias_trabajados)
        infonavit = calcular_infonavit_por_incidencia(empleado, Decimal("0"), dias_trabajados)

        total_deducciones = isr + imss + sar + infonavit + prestamos + otras_deducciones
        neto_pagar = total_percepciones - total_deducciones

        return {
            "id_empleado": getattr(empleado, "numero_empleado", ""),
            "nombre": getattr(empleado, "nombre", ""),
            "puesto": getattr(empleado, "puesto", ""),
            "departamento": getattr(empleado, "departamento", ""),
            "sueldo_diario": float(_round(sueldo_diario)),
            "dias_trabajados": float(_round(dias_trabajados)),
            "sueldo_base": float(_round(sueldo_base)),
            "bonos": float(_round(bonos)),
            "comisiones": float(_round(comisiones)),
            "isr": float(_round(isr)),
            "imss": float(_round(imss)),
            "sar": float(_round(sar)),
            "infonavit": float(_round(infonavit)),
            "prestamos": float(_round(prestamos)),
            "otras_deducciones": float(_round(otras_deducciones)),
            "total_percepciones": float(_round(total_percepciones)),
            "total_deducciones": float(_round(total_deducciones)),
            "neto_pagar": float(_round(neto_pagar)),
        }

    except Exception as e:
        print("Error en calcular_nomina_empleado_basico:", e)
        return {}
