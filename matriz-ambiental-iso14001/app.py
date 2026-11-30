"""Matriz de Obligaciones y Cumplimiento Ambiental (ISO 14001) – aplicación Streamlit.

Ejecutar localmente:  streamlit run app.py
"""
from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st

from core import db
from core.constants import *
from core.export import exportar_excel, plantilla_vacia
from core.logic import generar_alertas, indice_cumplimiento, puntaje, criticidad, to_date

st.set_page_config(page_title="Matriz Ambiental ISO 14001", page_icon="🌿", layout="wide")
db.init_db()

COLOR_CUMPL = {"Cumple": "#2E9E6B", "Cumple parcialmente": "#F2C14E", "No cumple": "#D64545", "No evaluado": "#9AA5B1", "No aplica": "#6CA6D9"}
COLOR_CRIT = {"Bajo": "#2E9E6B", "Medio": "#F2C14E", "Alto": "#F28C38", "Crítico": "#D64545"}

st.markdown("""<style>
.block-container{padding-top:1.6rem}
div[data-testid="stMetric"]{background:#F1F6F4;border-left:5px solid #1B7F5C;padding:.7rem 1rem;border-radius:8px}
.aviso{background:#FFF8E1;border-left:5px solid #F2C14E;padding:.6rem 1rem;border-radius:6px;font-size:.9rem}
</style>""", unsafe_allow_html=True)

AVISO = ("⚠️ **Aviso legal:** esta herramienta **no contiene ni garantiza información normativa**. Cada requisito debe ser "
         "ingresado y **verificado por el usuario en la fuente oficial** (vigencia, modificaciones y aplicabilidad).")


# ------------------------------------------------------------------ utilidades
def choice_or_other(label, options, default, key):
    """Selectbox con opción 'Otro' que abre un campo de texto (formulario dinámico)."""
    opts = list(options) + [OTRO]
    idx = opts.index(default) if default in opts else (len(opts) - 1 if default else 0)
    sel = st.selectbox(label, opts, index=idx, key=f"{key}_s")
    if sel == OTRO:
        return st.text_input(f"{label} – especifique", value=default if default not in options else "", key=f"{key}_t")
    return sel


def go(page, edit_id=None):
    st.session_state.page = page
    st.session_state.edit_id = edit_id


def style_df(df):
    def c1(v): return f"background-color:{COLOR_CUMPL.get(v, '')}33" if v in COLOR_CUMPL else ""
    def c2(v): return f"background-color:{COLOR_CRIT.get(v, '')}55" if v in COLOR_CRIT else ""
    s = df.style
    m = getattr(s, "map", None) or s.applymap
    return m(c2, subset=["criticidad"] if "criticidad" in df else []).pipe(lambda x: (getattr(x, "map", None) or x.applymap)(c1, subset=["cumplimiento"]) if "cumplimiento" in df else x)


# ------------------------------------------------------------------ sidebar
st.sidebar.title("🌿 Matriz Ambiental")
st.sidebar.caption("ISO 14001 · Obligaciones de cumplimiento")
orgs = db.listar_orgs()
PAGES = ["📊 Panel de indicadores", "📋 Matriz", "➕ Registrar / editar requisito", "🚨 Alertas", "🔗 Fuentes oficiales", "📤 Exportar / Importar", "🏢 Organización"]
st.session_state.setdefault("page", PAGES[-1] if orgs.empty else PAGES[0])
st.session_state.setdefault("edit_id", None)
st.session_state.setdefault("ver", 0)

if orgs.empty:
    st.session_state.page = PAGES[-1]
    org = None
else:
    nombre = st.sidebar.selectbox("Organización", orgs["nombre"].tolist())
    org = orgs[orgs["nombre"] == nombre].iloc[0].to_dict()
page = st.sidebar.radio("Menú", PAGES, key="page")
dias_aviso = st.sidebar.slider("Días de anticipación para alertas", 7, 120, 30)
st.sidebar.divider()
st.sidebar.markdown("<div class='aviso'>Verifique siempre la vigencia y aplicabilidad de cada norma en fuentes oficiales.</div>", unsafe_allow_html=True)

df = db.obtener_matriz(int(org["id"])) if org else pd.DataFrame()
alertas = generar_alertas(df, dias_aviso) if not df.empty else pd.DataFrame()

# ------------------------------------------------------------------ Organización
if page == PAGES[6]:
    st.title("🏢 Organización")
    st.markdown(AVISO)
    modo = "Editar organización actual" if org else "Nueva organización"
    if org:
        modo = st.radio("Acción", ["Editar organización actual", "Nueva organización"], horizontal=True)
    base = org if (org and modo.startswith("Editar")) else {}
    with st.form("org"):
        c1, c2 = st.columns(2)
        nombre_o = c1.text_input("Razón social / nombre*", base.get("nombre", ""))
        sectores = list(SECTORES)
        sector = c2.selectbox("Sector económico", sectores, index=sectores.index(base["sector"]) if base.get("sector") in sectores else 0)
        actividad = st.text_input("Actividad principal", base.get("actividad", ""))
        c3, c4, c5 = st.columns(3)
        ubic = c3.text_input("Ubicación", base.get("ubicacion", ""))
        pais = c4.text_input("País", base.get("pais", ""))
        resp = c5.text_input("Responsable del SGA", base.get("responsable_sga", ""))
        if st.form_submit_button("💾 Guardar", type="primary"):
            if not nombre_o.strip():
                st.error("El nombre es obligatorio.")
            else:
                try:
                    db.guardar_org(dict(nombre=nombre_o.strip(), sector=sector, actividad=actividad, ubicacion=ubic, pais=pais, responsable_sga=resp),
                                   int(base["id"]) if base else None)
                    st.success("Organización guardada."); st.rerun()
                except Exception as e:
                    st.error(f"No se pudo guardar (¿nombre duplicado?): {e}")
    if org:
        with st.expander("🗑️ Eliminar organización y toda su matriz"):
            if st.checkbox("Confirmo que deseo eliminarla definitivamente") and st.button("Eliminar", type="primary"):
                db.eliminar_org(int(org["id"])); st.rerun()
    st.stop()

# ------------------------------------------------------------------ Panel
if page == PAGES[0]:
    st.title(f"📊 Panel de indicadores · {org['nombre']}")
    st.caption(f"{org['sector']} · {org['actividad']} · {date.today():%d/%m/%Y}")
    if df.empty:
        st.info("Aún no hay requisitos. Registre el primero en **➕ Registrar / editar requisito** o cargue datos de ejemplo.")
        if st.button("Cargar 3 filas de EJEMPLO (marcadores, sin normas reales)"):
            for i, (comp, cum) in enumerate([("Agua", "Cumple"), ("Residuos peligrosos", "No cumple"), ("Ruido", "No evaluado")]):
                db.guardar_registro(int(org["id"]), dict(
                    codigo=f"EJ-{i+1:02d}", tipo_norma="Otro", norma="[EJEMPLO] Complete con la norma real", jurisdiccion="Nacional",
                    requisito="[EJEMPLO] Describa la obligación según el texto oficial", estado_vigencia="No verificada", aplicabilidad="No confirmada",
                    proceso="Proceso ejemplo", actividad="Actividad ejemplo", aspecto="Aspecto ejemplo", impacto="Impacto ejemplo", componente=comp,
                    cumplimiento=cum, prob=3, sev=4 if cum == "No cumple" else 2, accion="Definir acción" if cum == "No cumple" else "",
                    responsable="Responsable ejemplo", estado_accion="Pendiente" if cum == "No cumple" else "Sin acción requerida"), None)
            st.rerun()
        st.stop()
    cnt = df["cumplimiento"].value_counts()
    k = st.columns(6)
    k[0].metric("Requisitos", len(df))
    k[1].metric("Índice de cumplimiento", f"{indice_cumplimiento(df)} %")
    k[2].metric("No cumple", int(cnt.get("No cumple", 0)))
    k[3].metric("Parcial", int(cnt.get("Cumple parcialmente", 0)))
    k[4].metric("Sin evaluar", int(cnt.get("No evaluado", 0)))
    k[5].metric("Alertas críticas", int((alertas["Nivel"] == "Crítica").sum()) if not alertas.empty else 0)
    st.caption("Índice = (Cumple + 0,5 × Parcial) / (Total − No aplica − No evaluado).")

    c1, c2 = st.columns(2)
    fig = px.pie(df, names="cumplimiento", hole=.5, color="cumplimiento", color_discrete_map=COLOR_CUMPL, title="Estado de cumplimiento")
    c1.plotly_chart(fig, use_container_width=True)
    comp = df.assign(componente=df["componente"].str.split("; ")).explode("componente")
    comp = comp[comp["componente"] != ""].groupby(["componente", "cumplimiento"]).size().reset_index(name="n")
    c2.plotly_chart(px.bar(comp, x="n", y="componente", color="cumplimiento", orientation="h", color_discrete_map=COLOR_CUMPL,
                           title="Cumplimiento por componente ambiental"), use_container_width=True)
    c3, c4 = st.columns(2)
    heat = df.groupby(["sev", "prob"]).size().reset_index(name="n")
    c3.plotly_chart(px.density_heatmap(heat, x="prob", y="sev", z="n", nbinsx=5, nbinsy=5, histfunc="sum", color_continuous_scale="YlOrRd",
                                       title="Mapa de riesgo (Probabilidad × Severidad)", labels={"prob": "Probabilidad", "sev": "Severidad"}), use_container_width=True)
    crit = df["criticidad"].value_counts().reindex(CRITICIDAD, fill_value=0).reset_index()
    crit.columns = ["criticidad", "n"]
    c4.plotly_chart(px.bar(crit, x="criticidad", y="n", color="criticidad", color_discrete_map=COLOR_CRIT, title="Nivel de criticidad"), use_container_width=True)
    resp = df[df["responsable"] != ""].groupby(["responsable", "estado_accion"]).size().reset_index(name="n")
    if not resp.empty:
        st.plotly_chart(px.bar(resp, x="responsable", y="n", color="estado_accion", title="Acciones por responsable y estado"), use_container_width=True)

# ------------------------------------------------------------------ Matriz
elif page == PAGES[1]:
    st.title("📋 Matriz de obligaciones y cumplimiento")
    if df.empty:
        st.info("Sin registros."); st.button("➕ Registrar el primer requisito", on_click=go, args=(PAGES[2], None)); st.stop()
    with st.expander("🔎 Filtros", expanded=True):
        f1, f2, f3, f4 = st.columns(4)
        txt = f1.text_input("Texto libre")
        fc = f2.multiselect("Cumplimiento", CUMPLIMIENTO)
        fk = f3.multiselect("Criticidad", CRITICIDAD)
        fv = f4.multiselect("Vigencia", VIGENCIA)
        g1, g2, g3 = st.columns(3)
        fcomp = g1.multiselect("Componente", COMPONENTES)
        fresp = g2.multiselect("Responsable", sorted(set(df["responsable"]) - {""}))
        fproc = g3.multiselect("Proceso", sorted(set(df["proceso"]) - {""}))
    v = df
    if txt: v = v[v.astype(str).apply(lambda r: txt.lower() in " ".join(r).lower(), axis=1)]
    if fc: v = v[v["cumplimiento"].isin(fc)]
    if fk: v = v[v["criticidad"].isin(fk)]
    if fv: v = v[v["estado_vigencia"].isin(fv)]
    if fresp: v = v[v["responsable"].isin(fresp)]
    if fproc: v = v[v["proceso"].isin(fproc)]
    if fcomp: v = v[v["componente"].apply(lambda s: any(c in s for c in fcomp))]
    st.caption(f"{len(v)} de {len(df)} requisitos · seleccione una fila para editar o eliminar")
    vista = v[["id", "codigo", "norma", "articulo", "proceso", "aspecto", "componente", "cumplimiento", "criticidad", "responsable", "plazo", "estado_accion", "estado_vigencia"]].reset_index(drop=True)
    ev = st.dataframe(style_df(vista), use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row",
                      column_config={"id": None, "plazo": st.column_config.TextColumn("Plazo")})
    sel = ev.selection.rows
    if sel:
        rid = int(vista.iloc[sel[0]]["id"])
        b1, b2, _ = st.columns([1, 1, 4])
        b1.button("✏️ Editar", on_click=go, args=(PAGES[2], rid), type="primary")
        if b2.button("🗑️ Eliminar"):
            db.eliminar_registro(rid); st.rerun()

# ------------------------------------------------------------------ Registro
elif page == PAGES[2]:
    eid = st.session_state.edit_id
    d = df[df["id"] == eid].iloc[0].to_dict() if (eid and not df.empty and eid in df["id"].values) else {}
    st.title("✏️ Editar requisito" if d else "➕ Nuevo requisito")
    st.markdown(AVISO)
    sfx = f"{eid or 'new'}_{st.session_state.ver}"
    k = lambda n: f"{n}_{sfx}"
    dd = lambda n: to_date(d.get(n))
    sel = lambda lbl, opts, n: st.selectbox(lbl, opts, index=opts.index(d[n]) if d.get(n) in opts else 0, key=k(n))

    t1, t2, t3, t4, t5 = st.tabs(["1️⃣ Requisito legal", "2️⃣ Vinculación ambiental", "3️⃣ Evaluación", "4️⃣ Riesgo y acciones", "5️⃣ Seguimiento"])
    with t1:
        c1, c2, c3 = st.columns(3)
        codigo = c1.text_input("Código", d.get("codigo") or db.siguiente_codigo(int(org["id"])), key=k("codigo"))
        tipo = c2.selectbox("Tipo de norma", TIPO_NORMA, index=TIPO_NORMA.index(d["tipo_norma"]) if d.get("tipo_norma") in TIPO_NORMA else 0, key=k("tipo"))
        jur = c3.selectbox("Jurisdicción", JURISDICCION, index=JURISDICCION.index(d["jurisdiccion"]) if d.get("jurisdiccion") in JURISDICCION else 1, key=k("jur"))
        norma = st.text_input("Norma (nombre y número, tal como figura en la fuente oficial)*", d.get("norma", ""), key=k("norma"))
        c4, c5 = st.columns(2)
        autoridad = c4.text_input("Autoridad competente", d.get("autoridad", ""), key=k("aut"))
        articulo = c5.text_input("Artículo / numeral", d.get("articulo", ""), key=k("art"))
        requisito = st.text_area("Requisito u obligación (resumen fiel al texto oficial)*", d.get("requisito", ""), key=k("req"))
        url = st.text_input("Enlace a la fuente oficial", d.get("fuente_url", ""), key=k("url"), placeholder="https://...")
        if url: st.link_button("🔗 Abrir fuente para verificar", url)
        c6, c7, c8 = st.columns(3)
        f_pub = c6.date_input("Fecha de publicación", dd("fecha_publicacion"), key=k("fpub"), format="DD/MM/YYYY")
        vig = c7.selectbox("Estado de vigencia", VIGENCIA, index=VIGENCIA.index(d["estado_vigencia"]) if d.get("estado_vigencia") in VIGENCIA else 0, key=k("vig"))
        apl = c8.selectbox("Aplicabilidad a la organización", APLICABILIDAD, index=APLICABILIDAD.index(d["aplicabilidad"]) if d.get("aplicabilidad") in APLICABILIDAD else 0, key=k("apl"))
        if vig.startswith("Vigente") and not url:
            st.warning("Marcó la norma como verificada pero no registró la fuente oficial.")
    with t2:
        sug = SECTORES.get(org["sector"], [])
        proceso = st.text_input("Proceso", d.get("proceso", ""), key=k("proc"))
        actividad = st.text_input("Actividad", d.get("actividad", ""), key=k("act"))
        aspecto = choice_or_other("Aspecto ambiental" + (" (sugerencias del sector)" if sug else ""), sug, d.get("aspecto", ""), k("asp"))
        impacto = st.text_input("Impacto ambiental asociado", d.get("impacto", ""), key=k("imp"))
        prev = [c for c in d.get("componente", "").split("; ") if c in COMPONENTES]
        comps = st.multiselect("Componente(s) ambiental(es)", COMPONENTES, default=prev, key=k("comp"))
        otro_c = st.text_input("Otro componente (opcional)", "", key=k("ocomp"))
        componente = "; ".join(comps + ([otro_c] if otro_c else []))
    with t3:
        cumpl = st.radio("Estado de cumplimiento", CUMPLIMIENTO, index=CUMPLIMIENTO.index(d["cumplimiento"]) if d.get("cumplimiento") in CUMPLIMIENTO else 3, horizontal=True, key=k("cum"))
        evid = st.text_area("Evidencia / registro que sustenta la evaluación", d.get("evidencia", ""), key=k("evid"))
        f_eval = st.date_input("Fecha de evaluación", dd("fecha_evaluacion") or date.today(), key=k("feval"), format="DD/MM/YYYY")
        if cumpl in ("Cumple", "Cumple parcialmente") and not evid:
            st.warning("Registre la evidencia que demuestra el cumplimiento (ISO 14001, 9.1.2).")
    with t4:
        c1, c2, c3 = st.columns(3)
        prob = c1.slider("Probabilidad (1 = remota … 5 = casi segura)", 1, 5, int(d.get("prob") or 1), key=k("prob"))
        sev = c2.slider("Severidad (1 = leve … 5 = catastrófica)", 1, 5, int(d.get("sev") or 1), key=k("sev"))
        p = puntaje(prob, sev); crit = criticidad(p)
        c3.metric("Criticidad", f"{crit} ({p}/25)")
        accion = st.text_area("Medida correctiva / preventiva", d.get("accion", ""), key=k("acc"))
        c4, c5, c6 = st.columns(3)
        responsable = c4.text_input("Responsable", d.get("responsable", ""), key=k("resp"))
        plazo = c5.date_input("Plazo de ejecución", dd("plazo"), key=k("plazo"), format="DD/MM/YYYY")
        est_acc = c6.selectbox("Estado de la acción", ESTADO_ACCION, index=ESTADO_ACCION.index(d["estado_accion"]) if d.get("estado_accion") in ESTADO_ACCION else 0, key=k("eacc"))
        c7, c8 = st.columns(2)
        indicador = c7.text_input("Indicador de seguimiento", d.get("indicador", ""), key=k("ind"), placeholder="Ej.: % de residuos entregados a EO-RS autorizada")
        meta = c8.text_input("Meta", d.get("meta", ""), key=k("meta"))
        if cumpl in ("No cumple", "Cumple parcialmente") and not (accion and responsable and plazo):
            st.warning("Para un incumplimiento defina medida, responsable y plazo.")
    with t5:
        c1, c2 = st.columns(2)
        f_ver = c1.date_input("Última verificación en fuente oficial", dd("fecha_verificacion"), key=k("fver"), format="DD/MM/YYYY")
        f_rev = c2.date_input("Próxima revisión normativa", dd("prox_revision"), key=k("frev"), format="DD/MM/YYYY")
        obs = st.text_area("Observaciones", d.get("observaciones", ""), key=k("obs"))

    s1, s2, _ = st.columns([1, 1, 4])
    if s1.button("💾 Guardar requisito", type="primary"):
        if not norma.strip() or not requisito.strip():
            st.error("Norma y requisito son obligatorios (pestaña 1).")
        else:
            iso = lambda x: x.isoformat() if x else ""
            db.guardar_registro(int(org["id"]), dict(
                codigo=codigo, tipo_norma=tipo, norma=norma, jurisdiccion=jur, autoridad=autoridad, articulo=articulo, requisito=requisito,
                fuente_url=url, fecha_publicacion=iso(f_pub), fecha_verificacion=iso(f_ver), prox_revision=iso(f_rev), estado_vigencia=vig,
                aplicabilidad=apl, proceso=proceso, actividad=actividad, aspecto=aspecto, impacto=impacto, componente=componente,
                cumplimiento=cumpl, evidencia=evid, fecha_evaluacion=iso(f_eval), prob=prob, sev=sev, accion=accion, responsable=responsable,
                plazo=iso(plazo), indicador=indicador, meta=meta, estado_accion=est_acc, observaciones=obs), eid)
            st.session_state.ver += 1; st.session_state.edit_id = None
            st.success("Requisito guardado."); st.rerun()
    if s2.button("🧹 Nuevo / limpiar"):
        st.session_state.ver += 1; st.session_state.edit_id = None; st.rerun()

# ------------------------------------------------------------------ Alertas
elif page == PAGES[3]:
    st.title("🚨 Alertas de cumplimiento y vencimientos")
    if alertas.empty:
        st.success("Sin alertas.")
    else:
        c = st.columns(4)
        for i, n in enumerate(["Crítica", "Alta", "Media", "Baja"]): c[i].metric(n, int((alertas["Nivel"] == n).sum()))
        niv = st.multiselect("Nivel", ["Crítica", "Alta", "Media", "Baja"], default=["Crítica", "Alta"])
        tip = st.multiselect("Tipo", sorted(alertas["Tipo de alerta"].unique()))
        a = alertas[alertas["Nivel"].isin(niv)]
        if tip: a = a[a["Tipo de alerta"].isin(tip)]
        st.dataframe(a.drop(columns="id"), use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ Fuentes
elif page == PAGES[4]:
    st.title("🔗 Fuentes oficiales de consulta")
    st.markdown(AVISO)
    st.caption("Enlaces a portales oficiales para que **usted** verifique textos vigentes. Confirme que la URL siga activa y consulte versiones consolidadas.")
    for pais, lst in FUENTES.items():
        with st.expander(pais, expanded=pais == org.get("pais")):
            for n, u in lst: st.markdown(f"- [{n}]({u})")
    st.subheader("Cola de verificación pendiente")
    pend = df[df["estado_vigencia"].isin(["No verificada", "Vigencia no confirmada"])][["codigo", "norma", "fuente_url", "estado_vigencia"]] if not df.empty else df
    st.dataframe(pend, use_container_width=True, hide_index=True,
                 column_config={"fuente_url": st.column_config.LinkColumn("Fuente")} if not pend.empty else None)

# ------------------------------------------------------------------ Exportar / Importar
else:
    st.title("📤 Exportar / Importar")
    st.info("En Streamlit Cloud el almacenamiento local puede reiniciarse: **descargue respaldos Excel con frecuencia** y reimpórtelos cuando sea necesario.")
    if df.empty:
        st.warning("No hay datos para exportar.")
    else:
        st.download_button("⬇️ Descargar matriz en Excel (Portada, Matriz, Alertas, Resumen + gráficos)",
                           exportar_excel(df, alertas, org), f"matriz_ambiental_{org['nombre']}_{date.today()}.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
    st.subheader("Importar desde Excel")
    st.download_button("Descargar plantilla vacía", plantilla_vacia(), "plantilla_matriz.xlsx")
    up = st.file_uploader("Archivo .xlsx (hoja 'Matriz', formato de exportación)", type=["xlsx"])
    if up and st.button("Importar filas (se agregan a la matriz actual)"):
        try:
            n = db.importar_df(int(org["id"]), pd.read_excel(up, sheet_name="Matriz"))
            st.success(f"{n} requisitos importados."); st.rerun()
        except Exception as e:
            st.error(f"Error al importar: {e}")
