
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
from pathlib import Path

# Configuracion
st.set_page_config(
    page_title="AgriClimate Analytics",
    page_icon="🌱",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "serving.db"

@st.cache_resource
def conectar_db():
    return duckdb.connect(str(DB_PATH), read_only=True)

@st.cache_data
def cargar_datos():
    con = conectar_db()

    agricultura = con.sql("""
        SELECT
            f.*,
            c.tipo_cultivo,
            c.estrategia,
            u.pais,
            u.region,
            t.decada
        FROM fact_agricultura_df1 f
        LEFT JOIN dim_cultivo_df1 c
            ON f.cultivo_id = c.cultivo_id
        LEFT JOIN dim_ubicacion_df1 u
            ON f.ubicacion_id = u.ubicacion_id
        LEFT JOIN dim_tiempo_df1 t
            ON f.anio = t.anio
    """).df()

    clima = con.sql("""
        SELECT
            f.*,
            u.ciudad,
            u.pais,
            t.anio,
            t.mes,
            t.dia
        FROM fact_clima_df2 f
        LEFT JOIN dim_ubicacion_df2 u
            ON f.ubicacion_id = u.ubicacion_id
        LEFT JOIN dim_tiempo_df2 t
            ON f.fecha = t.fecha
    """).df()

    return agricultura, clima


try:
    agricultura, clima = cargar_datos()
except Exception as e:
    st.error(f"Error al cargar la base de datos: {e}")
    st.stop()


# Encabezado
st.title("🌱 AgriClimate Analytics")
st.subheader("Análisis del impacto climático en el rendimiento agrícola")

st.markdown("""
Exploración de las relaciones entre las condiciones climáticas,
las estrategias de adaptación y el rendimiento de los cultivos.
""")

# Navegacion
seccion = st.sidebar.radio(
    "Navegación",
    [
        "Rendimiento agrícola",
        "Clima y adaptación",
        "Indicadores climáticos"
    ]
)


# --------------------------------------------------
# SECCION 1: RENDIMIENTO AGRICOLA
# --------------------------------------------------

if seccion == "Rendimiento agrícola":

    st.header("Rendimiento agrícola")

    st.sidebar.subheader("Filtros agrícolas")

    anios = sorted(agricultura["anio"].dropna().unique())
    paises = sorted(agricultura["pais"].dropna().unique())
    cultivos = sorted(agricultura["tipo_cultivo"].dropna().unique())

    anio_sel = st.sidebar.multiselect(
        "Año",
        anios,
        default=anios
    )

    pais_sel = st.sidebar.multiselect(
        "País",
        paises,
        default=paises
    )

    cultivo_sel = st.sidebar.multiselect(
        "Cultivo",
        cultivos,
        default=cultivos
    )

    df = agricultura[
        agricultura["anio"].isin(anio_sel)
        & agricultura["pais"].isin(pais_sel)
        & agricultura["tipo_cultivo"].isin(cultivo_sel)
    ]

    if df.empty:
        st.warning("No existen registros para los filtros seleccionados.")
        st.stop()

    # Indicadores
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Rendimiento promedio",
        f"{df['rendimiento_ton_ha'].mean():.2f} ton/ha"
    )

    c2.metric(
        "Temperatura promedio",
        f"{df['temp_promedio_c'].mean():.2f} °C"
    )

    c3.metric(
        "Precipitación promedio",
        f"{df['precipitacion_mm'].mean():.2f} mm"
    )

    c4.metric(
        "Registros analizados",
        f"{len(df):,}"
    )

    st.divider()

    # Grafica 1
    st.subheader("Rendimiento promedio por cultivo")

    rendimiento_cultivo = (
        df.groupby("tipo_cultivo", as_index=False)
        ["rendimiento_ton_ha"].mean()
    )

    fig1 = px.bar(
        rendimiento_cultivo,
        x="tipo_cultivo",
        y="rendimiento_ton_ha",
        color="tipo_cultivo",
        labels={
            "tipo_cultivo": "Cultivo",
            "rendimiento_ton_ha": "Rendimiento (ton/ha)"
        }
    )

    st.plotly_chart(fig1, use_container_width=True)

    # Grafica 2
    st.subheader("Evolución del rendimiento agrícola")

    rendimiento_anual = (
        df.groupby("anio", as_index=False)
        ["rendimiento_ton_ha"].mean()
    )

    fig2 = px.line(
        rendimiento_anual,
        x="anio",
        y="rendimiento_ton_ha",
        markers=True,
        labels={
            "anio": "Año",
            "rendimiento_ton_ha": "Rendimiento (ton/ha)"
        }
    )

    st.plotly_chart(fig2, use_container_width=True)

    # Grafica 3
    st.subheader("Rendimiento por país")

    rendimiento_pais = (
        df.groupby("pais", as_index=False)
        ["rendimiento_ton_ha"].mean()
        .sort_values("rendimiento_ton_ha", ascending=False)
    )

    fig3 = px.bar(
        rendimiento_pais,
        x="pais",
        y="rendimiento_ton_ha",
        color="rendimiento_ton_ha",
        labels={
            "pais": "País",
            "rendimiento_ton_ha": "Rendimiento (ton/ha)"
        }
    )

    st.plotly_chart(fig3, use_container_width=True)


# --------------------------------------------------
# SECCION 2: CLIMA Y ADAPTACION
# --------------------------------------------------

elif seccion == "Clima y adaptación":

    st.header("Factores climáticos y estrategias de adaptación")

    st.sidebar.subheader("Filtros de adaptación")

    estrategias = sorted(
        agricultura["estrategia"].dropna().unique()
    )

    cultivos = sorted(
        agricultura["tipo_cultivo"].dropna().unique()
    )

    estrategia_sel = st.sidebar.multiselect(
        "Estrategia",
        estrategias,
        default=estrategias
    )

    cultivo_sel = st.sidebar.multiselect(
        "Cultivo",
        cultivos,
        default=cultivos
    )

    df = agricultura[
        agricultura["estrategia"].isin(estrategia_sel)
        & agricultura["tipo_cultivo"].isin(cultivo_sel)
    ]

    if df.empty:
        st.warning("No existen registros para los filtros seleccionados.")
        st.stop()

    # Grafica 1
    st.subheader("Temperatura y rendimiento")

    fig1 = px.scatter(
        df,
        x="temp_promedio_c",
        y="rendimiento_ton_ha",
        color="tipo_cultivo",
        hover_data=["pais", "anio", "estrategia"],
        labels={
            "temp_promedio_c": "Temperatura (°C)",
            "rendimiento_ton_ha": "Rendimiento (ton/ha)"
        }
    )

    st.plotly_chart(fig1, use_container_width=True)

    # Grafica 2
    st.subheader("Precipitación y rendimiento")

    fig2 = px.scatter(
        df,
        x="precipitacion_mm",
        y="rendimiento_ton_ha",
        color="tipo_cultivo",
        hover_data=["pais", "estrategia"],
        labels={
            "precipitacion_mm": "Precipitación (mm)",
            "rendimiento_ton_ha": "Rendimiento (ton/ha)"
        }
    )

    st.plotly_chart(fig2, use_container_width=True)

    # Grafica 3
    st.subheader("Rendimiento según estrategia de adaptación")

    estrategia_rendimiento = (
        df.groupby("estrategia", as_index=False)
        ["rendimiento_ton_ha"].mean()
        .sort_values("rendimiento_ton_ha", ascending=False)
    )

    fig3 = px.bar(
        estrategia_rendimiento,
        x="estrategia",
        y="rendimiento_ton_ha",
        color="estrategia",
        labels={
            "estrategia": "Estrategia",
            "rendimiento_ton_ha": "Rendimiento (ton/ha)"
        }
    )

    st.plotly_chart(fig3, use_container_width=True)

    # Grafica 4
    st.subheader("Riego y rendimiento")

    fig4 = px.scatter(
        df,
        x="acceso_riego_pct",
        y="rendimiento_ton_ha",
        color="estrategia",
        labels={
            "acceso_riego_pct": "Acceso al riego (%)",
            "rendimiento_ton_ha": "Rendimiento (ton/ha)"
        }
    )

    st.plotly_chart(fig4, use_container_width=True)


# --------------------------------------------------
# SECCION 3: INDICADORES CLIMATICOS
# --------------------------------------------------

elif seccion == "Indicadores climáticos":

    st.header("Indicadores climáticos")

    st.sidebar.subheader("Filtros climáticos")

    paises = sorted(clima["pais"].dropna().unique())
    anios = sorted(clima["anio"].dropna().unique())

    pais_sel = st.sidebar.multiselect(
        "País",
        paises,
        default=paises
    )

    anio_sel = st.sidebar.multiselect(
        "Año",
        anios,
        default=anios
    )

    df = clima[
        clima["pais"].isin(pais_sel)
        & clima["anio"].isin(anio_sel)
    ]

    if df.empty:
        st.warning("No existen registros para los filtros seleccionados.")
        st.stop()

    # Indicadores
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Temperatura promedio",
              f"{df['temperatura'].mean():.2f} °C")

    c2.metric("Humedad promedio",
              f"{df['humedad'].mean():.2f}")

    c3.metric("Precipitación promedio",
              f"{df['precipitacion'].mean():.2f}")

    c4.metric("Registros analizados", f"{len(df):,}")

    st.divider()

    # Grafica 1
    st.subheader("Temperatura promedio por año")

    temp_anual = (
        df.groupby("anio", as_index=False)
        ["temperatura"].mean()
    )

    fig1 = px.line(
        temp_anual,
        x="anio",
        y="temperatura",
        markers=True,
        labels={
            "anio": "Año",
            "temperatura": "Temperatura"
        }
    )

    st.plotly_chart(fig1, use_container_width=True)

    # Grafica 2
    st.subheader("Precipitación por mes")

    lluvia_mensual = (
        df.groupby("mes", as_index=False)
        ["precipitacion"].mean()
    )

    fig2 = px.bar(
        lluvia_mensual,
        x="mes",
        y="precipitacion",
        labels={
            "mes": "Mes",
            "precipitacion": "Precipitación"
        }
    )

    st.plotly_chart(fig2, use_container_width=True)

    # Grafica 3
    st.subheader("Relación entre temperatura y humedad")

    fig3 = px.scatter(
        df,
        x="temperatura",
        y="humedad",
        color="pais",
        labels={
            "temperatura": "Temperatura",
            "humedad": "Humedad"
        }
    )

    st.plotly_chart(fig3, use_container_width=True)


# Pie de pagina
st.divider()
st.caption(
    "AgriClimate Analytics | Proyecto Final - Fundamentos de Ingeniería de Datos"
)
