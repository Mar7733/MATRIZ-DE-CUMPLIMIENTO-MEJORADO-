"""Exportación profesional a Excel (openpyxl)."""
from datetime import date
from io import BytesIO
import pandas as pd
from openpyxl.chart import PieChart, BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from .constants import LABELS, CUMPLIMIENTO, CRITICIDAD
from .logic import indice_cumplimiento

VERDE = "1B7F5C"
COLORES = {"Cumple": "C6EFCE", "Cumple parcialmente": "FFEB9C", "No cumple": "FFC7CE", "No evaluado": "D9D9D9", "No aplica": "DDEBF7",
           "Bajo": "C6EFCE", "Medio": "FFEB9C", "Alto": "F8CBAD", "Crítico": "FF9999"}
AVISO = ("AVISO: Esta matriz es una herramienta de gestión. La vigencia y aplicabilidad de cada norma deben verificarse "
         "en las fuentes oficiales; los estados 'No verificada' o 'No confirmada' indican que aún no fue validada.")
_thin = Side(style="thin", color="BFBFBF")
BORDE = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)


def _header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=VERDE)
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        cell.border = BORDE


def exportar_excel(df: pd.DataFrame, alertas: pd.DataFrame, org: dict) -> bytes:
    cols = [c for c in LABELS if c in df.columns]
    mat = df[cols].rename(columns=LABELS)
    al = alertas.drop(columns=["id"], errors="ignore") if not alertas.empty else pd.DataFrame(columns=["Nivel", "Tipo de alerta", "Código", "Norma", "Detalle", "Responsable"])
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame().to_excel(xw, sheet_name="Portada")
        mat.to_excel(xw, sheet_name="Matriz", index=False)
        al.to_excel(xw, sheet_name="Alertas", index=False)
        r1 = df["cumplimiento"].value_counts().reindex(CUMPLIMIENTO, fill_value=0).rename_axis("Estado").reset_index(name="Cantidad")
        r2 = df["criticidad"].value_counts().reindex(CRITICIDAD, fill_value=0).rename_axis("Criticidad").reset_index(name="Cantidad")
        r1.to_excel(xw, sheet_name="Resumen", index=False, startrow=3)
        r2.to_excel(xw, sheet_name="Resumen", index=False, startrow=3, startcol=4)
        wb = xw.book

        ws = wb["Portada"]; ws.sheet_view.showGridLines = False
        ws["B2"] = "MATRIZ DE OBLIGACIONES Y CUMPLIMIENTO AMBIENTAL"; ws["B2"].font = Font(size=16, bold=True, color=VERDE)
        ws["B3"] = "Basada en la ISO 14001 (6.1.3 Obligaciones de cumplimiento / 9.1.2 Evaluación del cumplimiento)"
        datos = [("Organización", org.get("nombre")), ("Sector", org.get("sector")), ("Actividad", org.get("actividad")),
                 ("Ubicación / País", f"{org.get('ubicacion', '')} / {org.get('pais', '')}"), ("Responsable SGA", org.get("responsable_sga")),
                 ("Fecha de emisión", date.today().isoformat()), ("Requisitos registrados", len(df)),
                 ("Índice de cumplimiento", f"{indice_cumplimiento(df)} %")]
        for i, (k, v) in enumerate(datos, start=5):
            ws.cell(row=i, column=2, value=k).font = Font(bold=True); ws.cell(row=i, column=3, value=v)
        ws["B14"] = AVISO; ws["B14"].alignment = Alignment(wrap_text=True, vertical="top"); ws.merge_cells("B14:E18")
        ws.column_dimensions["B"].width = 28; ws.column_dimensions["C"].width = 55

        ws = wb["Matriz"]; _header(ws, 1, len(cols)); ws.freeze_panes = "C2"; ws.auto_filter.ref = ws.dimensions
        ws.row_dimensions[1].height = 42
        for j, c in enumerate(cols, start=1):
            ws.column_dimensions[get_column_letter(j)].width = 48 if c in ("requisito", "accion", "norma", "impacto") else 22
            for i in range(2, ws.max_row + 1):
                cell = ws.cell(row=i, column=j); cell.border = BORDE
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                if c in ("cumplimiento", "criticidad") and cell.value in COLORES:
                    cell.fill = PatternFill("solid", fgColor=COLORES[cell.value])

        ws = wb["Alertas"]; _header(ws, 1, ws.max_column); ws.freeze_panes = "A2"
        for j, w in enumerate([10, 26, 12, 40, 55, 22], start=1): ws.column_dimensions[get_column_letter(j)].width = w
        nivel_col = {"Crítica": "FF9999", "Alta": "F8CBAD", "Media": "FFEB9C", "Baja": "DDEBF7"}
        for i in range(2, ws.max_row + 1):
            v = ws.cell(row=i, column=1).value
            if v in nivel_col: ws.cell(row=i, column=1).fill = PatternFill("solid", fgColor=nivel_col[v])

        ws = wb["Resumen"]; ws["A1"] = "Resumen de indicadores"; ws["A1"].font = Font(size=14, bold=True, color=VERDE)
        ws["A2"] = f"Índice de cumplimiento: {indice_cumplimiento(df)} %  |  Alertas: {len(alertas)}"
        for c in (1, 2, 5, 6):
            cell = ws.cell(row=4, column=c); cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor=VERDE)
        pie = PieChart(); pie.title = "Estado de cumplimiento"
        pie.add_data(Reference(ws, min_col=2, min_row=4, max_row=4 + len(r1)), titles_from_data=True)
        pie.set_categories(Reference(ws, min_col=1, min_row=5, max_row=4 + len(r1))); pie.height, pie.width = 8, 12
        ws.add_chart(pie, "A12")
        bar = BarChart(); bar.title = "Criticidad"; bar.type = "col"
        bar.add_data(Reference(ws, min_col=6, min_row=4, max_row=4 + len(r2)), titles_from_data=True)
        bar.set_categories(Reference(ws, min_col=5, min_row=5, max_row=4 + len(r2))); bar.height, bar.width = 8, 12
        ws.add_chart(bar, "F12")
        for col in "ABCDEF": ws.column_dimensions[col].width = 22
    return buf.getvalue()


def plantilla_vacia() -> bytes:
    buf = BytesIO()
    pd.DataFrame(columns=[v for k, v in LABELS.items() if k not in ("puntaje", "criticidad")]).to_excel(buf, sheet_name="Matriz", index=False)
    return buf.getvalue()
