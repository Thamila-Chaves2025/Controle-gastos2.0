import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date
from io import BytesIO
from gastos import (
    carregar_dados,
    adicionar_gasto,
    resumo_por_categoria,
    resumo_por_mes,
    CATEGORIAS,
    CORES_CATEGORIAS,
)

st.set_page_config(
    page_title="Controle de Gastos",
    page_icon="🇹🇨​",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=DM+Sans:wght@400;500&display=swap');

    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    h1, h2, h3 { font-family: 'Syne', sans-serif !important; }

    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 16px;
        padding: 20px 24px;
        color: white;
    }
    .metric-card .label {
        font-size: 0.78rem;
        color: #888;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-bottom: 6px;
    }
    .metric-card .value {
        font-family: 'Syne', sans-serif;
        font-size: 1.9rem;
        font-weight: 800;
        color: #fff;
    }
    .metric-card .delta {
        font-size: 0.8rem;
        color: #74C0FC;
        margin-top: 4px;
    }
    .section-title {
        font-family: 'Syne', sans-serif;
        font-size: 1.1rem;
        font-weight: 700;
        color: #e0e0e0;
        border-left: 4px solid #4ECDC4;
        padding-left: 12px;
        margin: 8px 0 16px 0;
    }
</style>
""", unsafe_allow_html=True)


def _layout_base(titulo: str) -> dict:
    return dict(
        title=dict(text=titulo, font=dict(family="Syne", size=16, color="#e0e0e0"), x=0.01),
        paper_bgcolor="rgba(26,26,46,0.8)",
        plot_bgcolor="rgba(26,26,46,0.0)",
        font=dict(family="DM Sans", color="#aaa"),
        margin=dict(l=16, r=16, t=48, b=16),
        height=340,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=12)),
    )


def grafico_pizza(df_resumo: pd.DataFrame) -> go.Figure:
    fig = px.pie(
        df_resumo,
        names="Categoria",
        values="Valor",
        hole=0.55,
        color="Categoria",
        color_discrete_map=CORES_CATEGORIAS,
    )
    fig.update_traces(
        textposition="outside",
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>R$ %{value:,.2f}<br>%{percent}<extra></extra>",
    )
    fig.update_layout(**_layout_base("Gastos por Categoria"))
    return fig


def grafico_barras(df_resumo: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        df_resumo.sort_values("Valor"),
        x="Valor",
        y="Categoria",
        orientation="h",
        color="Categoria",
        color_discrete_map=CORES_CATEGORIAS,
        text_auto=".2s",
    )
    fig.update_traces(
        hovertemplate="<b>%{y}</b>: R$ %{x:,.2f}<extra></extra>",
        textfont_size=11,
    )
    fig.update_layout(**_layout_base("Ranking por Categoria"), showlegend=False)
    fig.update_xaxes(tickprefix="R$ ", showgrid=True, gridcolor="rgba(255,255,255,0.05)")
    fig.update_yaxes(showgrid=False)
    return fig


def grafico_linha_temporal(df_mes: pd.DataFrame) -> go.Figure:
    fig = px.line(
        df_mes,
        x="Mês",
        y="Valor",
        markers=True,
        line_shape="spline",
    )
    fig.update_traces(
        line=dict(color="#4ECDC4", width=3),
        marker=dict(size=8, color="#FFE66D", line=dict(color="#4ECDC4", width=2)),
        hovertemplate="<b>%{x}</b><br>R$ %{y:,.2f}<extra></extra>",
    )
    fig.update_layout(**_layout_base("Evolução Mensal de Gastos"))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(tickprefix="R$ ", showgrid=True, gridcolor="rgba(255,255,255,0.05)")
    return fig


def render_formulario():
    st.markdown('<div class="section-title">➕ Adicionar Gasto</div>', unsafe_allow_html=True)
    col1, col2, col3, col4, col5 = st.columns([2, 2, 2, 2, 1])
    with col1:
        data_gasto = st.date_input("📅 Data do Gasto", value=date.today(), format="DD/MM/YYYY")
    with col2:
        descricao = st.text_input("Descrição", placeholder="Ex: Supermercado Extra")
    with col3:
        categoria = st.selectbox("Categoria", CATEGORIAS)
    with col4:
        valor = st.number_input("Valor (R$)", min_value=0.01, step=0.01, format="%.2f")
    with col5:
        st.markdown("<br>", unsafe_allow_html=True)
        submeter = st.button("💾 Salvar", use_container_width=True, type="primary")

    if submeter:
        if not descricao.strip():
            st.warning("⚠️ Preencha a descrição do gasto.")
        elif valor <= 0:
            st.warning("⚠️ O valor deve ser maior que zero.")
        else:
            with st.spinner("Salvando..."):
                adicionar_gasto(descricao.strip(), categoria, valor, data_gasto)
            st.success(f"✅ Gasto de **R$ {valor:.2f}** em *{categoria}* adicionado para {data_gasto.strftime('%d/%m/%Y')}!")
            st.rerun()


def render_filtro_mes(df: pd.DataFrame):
    st.markdown('<div class="section-title">🗓️ Filtrar por Mês</div>', unsafe_allow_html=True)
    if df.empty:
        return df, "Todos"

    df["_mes_periodo"] = pd.to_datetime(df["Data"]).dt.to_period("M")
    meses_disponiveis = sorted(df["_mes_periodo"].unique(), reverse=True)
    opcoes = ["Todos"] + [m.strftime("%B/%Y").capitalize() for m in meses_disponiveis]
    meses_map = {"Todos": None, **{m.strftime("%B/%Y").capitalize(): m for m in meses_disponiveis}}

    col_filtro, _ = st.columns([2, 4])
    with col_filtro:
        mes_selecionado = st.selectbox("Selecione o mês", opcoes)

    periodo = meses_map[mes_selecionado]
    df_filtrado = df[df["_mes_periodo"] == periodo].copy() if periodo else df.copy()
    df_filtrado = df_filtrado.drop(columns=["_mes_periodo"])
    df.drop(columns=["_mes_periodo"], inplace=True)
    return df_filtrado, mes_selecionado


def render_metricas(df: pd.DataFrame):
    total = df["Valor"].sum()
    maior_cat = df.groupby("Categoria")["Valor"].sum().idxmax() if not df.empty else "—"
    maior_val = df.groupby("Categoria")["Valor"].sum().max() if not df.empty else 0
    qtd = len(df)

    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (c1, "💰 Total de Gastos", f"R$ {total:,.2f}", ""),
        (c2, "📦 Nº de Lançamentos", str(qtd), ""),
        (c3, "📊 Maior Categoria", maior_cat, f"R$ {maior_val:,.2f}"),
        (c4, "📉 Média por Gasto", f"R$ {total/qtd:,.2f}" if qtd else "R$ 0,00", ""),
    ]
    for col, label, value, delta in cards:
        with col:
            delta_html = f'<div class="delta">{delta}</div>' if delta else ""
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">{label}</div>
                <div class="value">{value}</div>
                {delta_html}
            </div>
            """, unsafe_allow_html=True)


def render_graficos(df: pd.DataFrame):
    if df.empty:
        st.info("📭 Nenhum dado disponível para o período selecionado.")
        return

    df_cat = resumo_por_categoria(df)
    df_mes = resumo_por_mes(df)

    st.markdown('<div class="section-title">📊 Análise Visual</div>', unsafe_allow_html=True)
    col_pizza, col_barras = st.columns(2)
    with col_pizza:
        st.plotly_chart(grafico_pizza(df_cat), use_container_width=True)
    with col_barras:
        st.plotly_chart(grafico_barras(df_cat), use_container_width=True)
    if len(df_mes) > 1:
        st.plotly_chart(grafico_linha_temporal(df_mes), use_container_width=True)


def render_tabela(df: pd.DataFrame, label_mes: str):
    st.markdown('<div class="section-title">🗂️ Histórico de Gastos</div>', unsafe_allow_html=True)
    if df.empty:
        st.info("Nenhum gasto registrado para o período selecionado.")
        return

    nome_arquivo = f"gastos_{label_mes.replace('/', '-')}.xlsx"
    buffer = BytesIO()
    df_download = df.copy()
    df_download["Data"] = pd.to_datetime(df_download["Data"]).dt.strftime("%d/%m/%Y")
    df_download.to_excel(buffer, index=False)
    buffer.seek(0)

    col_titulo, col_btn = st.columns([5, 1])
    with col_btn:
        st.download_button(
            label="⬇️ Baixar Excel",
            data=buffer,
            file_name=nome_arquivo,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    df_exibir = df.copy()
    df_exibir["Valor"] = df_exibir["Valor"].map(lambda v: f"R$ {v:,.2f}")
    df_exibir["Data"] = pd.to_datetime(df_exibir["Data"]).dt.strftime("%d/%m/%Y")
    st.dataframe(
        df_exibir[["Data", "Descrição", "Categoria", "Valor"]],
        use_container_width=True,
        hide_index=True,
    )


def main():
    st.markdown(
        '<h1 style="margin-bottom:0">💸 Controle de Gastos TC</h1>'
        '<p style="color:#888;margin-top:4px;margin-bottom:24px">Acompanhe seus gastos com clareza e inteligência.</p>',
        unsafe_allow_html=True,
    )

    with st.spinner("Carregando dados..."):
        df = carregar_dados()

    render_formulario()
    st.divider()

    df_filtrado, label_mes = render_filtro_mes(df)
    st.divider()

    render_metricas(df_filtrado)
    st.divider()

    render_graficos(df_filtrado)
    st.divider()

    render_tabela(df_filtrado, label_mes)


if __name__ == "__main__":
    main()