"""Lógica de negocio: riesgo, criticidad, indicadores y alertas."""
from datetime import date
import pandas as pd


def puntaje(prob, sev) -> int:
    """Riesgo = Probabilidad x Severidad (escala 1-25)."""
    try:
        return int(prob) * int(sev)
    except (TypeError, ValueError):
        return 0


def criticidad(p: int) -> str:
    """Umbrales editables: <=4 Bajo, 5-9 Medio, 10-15 Alto, >=16 Crítico."""
    if p >= 16: return "Crítico"
    if p >= 10: return "Alto"
    if p >= 5: return "Medio"
    return "Bajo"


def to_date(v):
    if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
        return None
    try:
        return pd.to_datetime(v).date()
    except Exception:
        return None


def indice_cumplimiento(df: pd.DataFrame) -> float:
    """% = (Cumple + 0.5 x Parcial) / (Total - No aplica - No evaluado)."""
    if df.empty: return 0.0
    c = df["cumplimiento"].value_counts()
    base = len(df) - c.get("No aplica", 0) - c.get("No evaluado", 0)
    return 0.0 if base <= 0 else round(100 * (c.get("Cumple", 0) + 0.5 * c.get("Cumple parcialmente", 0)) / base, 1)


def generar_alertas(df: pd.DataFrame, dias_aviso: int = 30, hoy: date | None = None) -> pd.DataFrame:
    hoy = hoy or date.today()
    rows = []

    def add(r, tipo, detalle, nivel):
        rows.append({"Nivel": nivel, "Tipo de alerta": tipo, "Código": r["codigo"], "Norma": r["norma"],
                     "Detalle": detalle, "Responsable": r["responsable"], "id": r["id"]})

    for _, r in df.iterrows():
        cum, crit = r["cumplimiento"], r["criticidad"]
        if cum == "No cumple":
            add(r, "Incumplimiento", f"No cumple (criticidad {crit}).", "Crítica" if crit in ("Alto", "Crítico") else "Alta")
        elif cum == "Cumple parcialmente":
            add(r, "Incumplimiento parcial", f"Cumple parcialmente (criticidad {crit}).", "Media")
        elif cum == "No evaluado":
            add(r, "Pendiente de evaluación", "Requisito sin evaluar.", "Baja")
        if cum in ("No cumple", "Cumple parcialmente") and r["estado_accion"] != "Cerrada":
            f = to_date(r["plazo"])
            if f is None:
                add(r, "Acción sin plazo", "Incumplimiento sin plazo de corrección definido.", "Alta")
            elif f < hoy:
                add(r, "Acción vencida", f"Plazo vencido hace {(hoy - f).days} día(s) ({f}).", "Crítica")
            elif (f - hoy).days <= dias_aviso:
                add(r, "Acción por vencer", f"Vence en {(f - hoy).days} día(s) ({f}).", "Media")
        if cum != "No aplica":
            f = to_date(r["prox_revision"])
            if f is not None and f < hoy:
                add(r, "Revisión normativa vencida", f"Debió revisarse el {f}.", "Alta")
            elif f is not None and (f - hoy).days <= dias_aviso:
                add(r, "Revisión normativa próxima", f"Revisión el {f}.", "Baja")
            if r["estado_vigencia"] in ("No verificada", "Vigencia no confirmada"):
                add(r, "Vigencia sin confirmar", "Verifique la norma en la fuente oficial.", "Media")
            elif r["estado_vigencia"] == "Derogada":
                add(r, "Norma derogada", "Reemplace o retire este requisito.", "Alta")
            if r["aplicabilidad"] == "No confirmada":
                add(r, "Aplicabilidad sin confirmar", "Confirme si la norma aplica a la organización.", "Media")
    cols = ["Nivel", "Tipo de alerta", "Código", "Norma", "Detalle", "Responsable", "id"]
    out = pd.DataFrame(rows, columns=cols)
    orden = {"Crítica": 0, "Alta": 1, "Media": 2, "Baja": 3}
    return out.sort_values("Nivel", key=lambda s: s.map(orden), kind="stable").reset_index(drop=True) if not out.empty else out
