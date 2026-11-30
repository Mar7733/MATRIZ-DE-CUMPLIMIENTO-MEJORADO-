"""Almacenamiento SQLite. Archivo: data/matriz.db (o variable de entorno MATRIZ_DB).

NOTA Streamlit Cloud: el disco es efímero; descargue respaldos Excel periódicamente
o conecte una base externa reemplazando _connect().
"""
import os, sqlite3
from datetime import datetime
from pathlib import Path
import pandas as pd
from .constants import LABELS, DATE_COLS
from .logic import puntaje, criticidad

DB_PATH = Path(os.environ.get("MATRIZ_DB", Path(__file__).resolve().parent.parent / "data" / "matriz.db"))
INPUT_COLS = [c for c in LABELS if c not in ("puntaje", "criticidad")]


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    cols = ", ".join(f"{c} TEXT" for c in INPUT_COLS if c not in ("prob", "sev"))
    with _connect() as con:
        con.execute("CREATE TABLE IF NOT EXISTS organizaciones (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT UNIQUE, sector TEXT, actividad TEXT, ubicacion TEXT, pais TEXT, responsable_sga TEXT)")
        con.execute(f"CREATE TABLE IF NOT EXISTS matriz (id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER, {cols}, prob INTEGER, sev INTEGER, puntaje INTEGER, criticidad TEXT, actualizado TEXT)")


def listar_orgs() -> pd.DataFrame:
    with _connect() as con:
        return pd.read_sql("SELECT * FROM organizaciones ORDER BY nombre", con)


def guardar_org(d: dict, org_id: int | None = None) -> int:
    with _connect() as con:
        if org_id:
            con.execute("UPDATE organizaciones SET nombre=?, sector=?, actividad=?, ubicacion=?, pais=?, responsable_sga=? WHERE id=?",
                        (d["nombre"], d["sector"], d["actividad"], d["ubicacion"], d["pais"], d["responsable_sga"], org_id))
            return org_id
        cur = con.execute("INSERT INTO organizaciones (nombre,sector,actividad,ubicacion,pais,responsable_sga) VALUES (?,?,?,?,?,?)",
                          (d["nombre"], d["sector"], d["actividad"], d["ubicacion"], d["pais"], d["responsable_sga"]))
        return cur.lastrowid


def eliminar_org(org_id: int):
    with _connect() as con:
        con.execute("DELETE FROM matriz WHERE org_id=?", (org_id,))
        con.execute("DELETE FROM organizaciones WHERE id=?", (org_id,))


def obtener_matriz(org_id: int) -> pd.DataFrame:
    with _connect() as con:
        df = pd.read_sql("SELECT * FROM matriz WHERE org_id=? ORDER BY id", con, params=(org_id,))
    return df.fillna("")


def guardar_registro(org_id: int, d: dict, rec_id: int | None = None) -> int:
    d = dict(d)
    d["puntaje"] = puntaje(d.get("prob"), d.get("sev"))
    d["criticidad"] = criticidad(d["puntaje"])
    d["actualizado"] = datetime.now().isoformat(timespec="seconds")
    cols = INPUT_COLS + ["puntaje", "criticidad", "actualizado"]
    vals = [d.get(c, "") for c in cols]
    with _connect() as con:
        if rec_id:
            con.execute(f"UPDATE matriz SET {', '.join(c + '=?' for c in cols)} WHERE id=?", vals + [rec_id])
            return rec_id
        cur = con.execute(f"INSERT INTO matriz (org_id, {', '.join(cols)}) VALUES (?, {', '.join('?' * len(cols))})", [org_id] + vals)
        return cur.lastrowid


def eliminar_registro(rec_id: int):
    with _connect() as con:
        con.execute("DELETE FROM matriz WHERE id=?", (rec_id,))


def siguiente_codigo(org_id: int) -> str:
    with _connect() as con:
        n = con.execute("SELECT COUNT(*) FROM matriz WHERE org_id=?", (org_id,)).fetchone()[0]
    return f"REQ-{n + 1:03d}"


def importar_df(org_id: int, df: pd.DataFrame) -> int:
    """Importa un DataFrame con encabezados de LABELS (formato de exportación)."""
    inv = {v: k for k, v in LABELS.items()}
    df = df.rename(columns=inv)
    n = 0
    for _, r in df.iterrows():
        d = {c: ("" if pd.isna(r.get(c, "")) else r.get(c, "")) for c in INPUT_COLS}
        for c in DATE_COLS:
            p = pd.to_datetime(d[c], errors="coerce") if d[c] != "" else pd.NaT
            d[c] = "" if pd.isna(p) else str(p.date())
        for c in ("prob", "sev"):
            try: d[c] = min(5, max(1, int(float(d[c]))))
            except (TypeError, ValueError): d[c] = 1
        if not d["codigo"]:
            d["codigo"] = siguiente_codigo(org_id)
        guardar_registro(org_id, d)
        n += 1
    return n
