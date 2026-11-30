"""Catálogos y constantes de la aplicación."""

CUMPLIMIENTO = ["Cumple", "Cumple parcialmente", "No cumple", "No evaluado", "No aplica"]
VIGENCIA = ["No verificada", "Vigente (verificada en fuente oficial)", "Modificada", "Derogada", "Vigencia no confirmada"]
APLICABILIDAD = ["No confirmada", "Aplica (confirmada)", "No aplica (confirmada)"]
TIPO_NORMA = ["Constitución", "Ley", "Decreto / Decreto Supremo", "Reglamento", "Resolución", "Ordenanza / Norma local",
              "Norma técnica", "Permiso / Autorización / Licencia", "Compromiso del instrumento de gestión",
              "Requisito de clientes u otras partes interesadas", "Convenio / Tratado", "Otro"]
JURISDICCION = ["Internacional", "Nacional", "Regional / Estatal / Departamental", "Local / Municipal", "Sectorial", "Voluntario / Contractual"]
COMPONENTES = ["Agua", "Aire / Emisiones", "Suelo", "Residuos sólidos no peligrosos", "Residuos peligrosos",
               "Efluentes / Vertimientos", "Ruido", "Vibraciones", "Radiaciones", "Biodiversidad / Flora y fauna",
               "Energía", "Sustancias químicas", "Emergencias / Contingencias", "Cambio climático / GEI",
               "Paisaje / Uso del territorio", "Gestión ambiental general"]
ESTADO_ACCION = ["Sin acción requerida", "Pendiente", "En ejecución", "Cerrada", "Vencida"]
CRITICIDAD = ["Bajo", "Medio", "Alto", "Crítico"]
OTRO = "Otro (escribir)"

# Referencia genérica de aspectos típicos por sector (ayuda de llenado; NO es información legal).
SECTORES = {
    "Minería": ["Emisión de material particulado", "Generación de efluentes", "Manejo de relaves y desmonte", "Consumo de agua", "Uso de explosivos"],
    "Manufactura / Industria": ["Emisiones atmosféricas", "Generación de residuos peligrosos", "Consumo de energía", "Vertimiento de efluentes industriales", "Ruido"],
    "Agroindustria": ["Uso de agroquímicos", "Consumo de agua de riego", "Generación de residuos orgánicos", "Efluentes de proceso", "Emisiones de calderos"],
    "Construcción": ["Material particulado", "Generación de RCD (escombros)", "Ruido y vibraciones", "Manejo de combustibles", "Movimiento de tierras"],
    "Hidrocarburos / Energía": ["Derrames de hidrocarburos", "Emisiones de combustión", "Aguas de producción", "Residuos peligrosos", "Quema de gas"],
    "Servicios / Oficinas": ["Consumo de energía", "Consumo de papel", "Residuos de aparatos electrónicos", "Residuos comunes", "Consumo de agua"],
    "Salud": ["Residuos biocontaminados", "Residuos punzocortantes", "Efluentes hospitalarios", "Sustancias químicas", "Radiaciones ionizantes"],
    "Comercio / Retail": ["Residuos de empaques", "Consumo de energía", "Residuos peligrosos menores", "Emisiones de transporte"],
    "Transporte y logística": ["Emisiones vehiculares", "Residuos de mantenimiento", "Derrames de combustible", "Ruido", "Consumo de combustible"],
    "Pesca / Acuicultura": ["Efluentes de planta", "Residuos hidrobiológicos", "Emisiones de harina/aceite", "Consumo de agua", "Ruido"],
    "Otro": [],
}

# Columnas: nombre interno -> encabezado en Excel / UI
LABELS = {
    "codigo": "Código", "tipo_norma": "Tipo de norma", "norma": "Norma (nombre y número)", "jurisdiccion": "Jurisdicción",
    "autoridad": "Autoridad competente", "articulo": "Artículo / Numeral", "requisito": "Requisito u obligación",
    "fuente_url": "Fuente oficial (URL)", "fecha_publicacion": "Fecha de publicación", "fecha_verificacion": "Última verificación normativa",
    "prox_revision": "Próxima revisión normativa", "estado_vigencia": "Estado de vigencia", "aplicabilidad": "Aplicabilidad",
    "proceso": "Proceso", "actividad": "Actividad", "aspecto": "Aspecto ambiental", "impacto": "Impacto ambiental",
    "componente": "Componente ambiental", "cumplimiento": "Estado de cumplimiento", "evidencia": "Evidencia / Registro",
    "fecha_evaluacion": "Fecha de evaluación", "prob": "Probabilidad (1-5)", "sev": "Severidad (1-5)",
    "puntaje": "Puntaje de riesgo", "criticidad": "Criticidad", "accion": "Medida correctiva / preventiva",
    "responsable": "Responsable", "plazo": "Plazo de ejecución", "indicador": "Indicador de seguimiento", "meta": "Meta",
    "estado_accion": "Estado de la acción", "observaciones": "Observaciones",
}
DATE_COLS = ["fecha_publicacion", "fecha_verificacion", "prox_revision", "fecha_evaluacion", "plazo"]

# Portales oficiales de consulta normativa (verifique siempre la URL vigente y la versión consolidada).
FUENTES = {
    "Perú": [("SPIJ – Sistema Peruano de Información Jurídica", "https://spij.minjus.gob.pe"), ("Diario Oficial El Peruano", "https://www.elperuano.pe"), ("OEFA", "https://www.gob.pe/oefa"), ("MINAM", "https://www.gob.pe/minam")],
    "México": [("Diario Oficial de la Federación", "https://www.dof.gob.mx"), ("SEMARNAT", "https://www.gob.mx/semarnat"), ("PROFEPA", "https://www.gob.mx/profepa")],
    "Colombia": [("Secretaría del Senado – Normativa", "http://www.secretariasenado.gov.co"), ("SUIN-Juriscol", "https://www.suin-juriscol.gov.co"), ("Ministerio de Ambiente", "https://www.minambiente.gov.co")],
    "Chile": [("Biblioteca del Congreso – LeyChile", "https://www.bcn.cl/leychile"), ("Ministerio del Medio Ambiente", "https://mma.gob.cl"), ("SMA", "https://portal.sma.gob.cl")],
    "Argentina": [("InfoLEG", "https://www.argentina.gob.ar/normativa"), ("Boletín Oficial", "https://www.boletinoficial.gob.ar")],
    "Ecuador": [("Registro Oficial", "https://www.registroficial.gob.ec"), ("Ministerio del Ambiente", "https://www.ambiente.gob.ec")],
    "España / UE": [("BOE", "https://www.boe.es"), ("EUR-Lex", "https://eur-lex.europa.eu")],
    "Internacional": [("ISO 14001 (norma oficial)", "https://www.iso.org/standard/60857.html"), ("PNUMA", "https://www.unep.org")],
}
