import pandas as pd
import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
from datetime import date

CATEGORIAS = ["Alimentação", "Transporte", "Lazer", "Moradia", "Saúde", "Educação", "Outros"]

CORES_CATEGORIAS = {
    "Alimentação": "#FF6B6B",
    "Transporte": "#4ECDC4",
    "Lazer": "#FFE66D",
    "Moradia": "#A8DADC",
    "Saúde": "#95D5B2",
    "Educação": "#74C0FC",
    "Outros": "#CCC5B9",
}

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _conectar_planilha():
    credenciais = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=SCOPES,
    )
    cliente = gspread.authorize(credenciais)
    planilha = cliente.open(st.secrets["nome_planilha"])
    return planilha.sheet1


def carregar_dados() -> pd.DataFrame:
    aba = _conectar_planilha()
    dados = aba.get_all_records()

    if not dados:
        return pd.DataFrame(columns=["Data", "Descrição", "Categoria", "Valor"])

    df = pd.DataFrame(dados)
    df["Data"] = pd.to_datetime(df["Data"])
    df["Valor"] = pd.to_numeric(df["Valor"])
    return df


def adicionar_gasto(descricao: str, categoria: str, valor: float, data: date = None) -> None:
    aba = _conectar_planilha()
    data_salvar = data.strftime("%Y-%m-%d") if data else date.today().strftime("%Y-%m-%d")
    aba.append_row([data_salvar, descricao, categoria, valor])


def resumo_por_categoria(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("Categoria")["Valor"]
        .sum()
        .reset_index()
        .sort_values("Valor", ascending=False)
    )


def resumo_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Mês"] = pd.to_datetime(df["Data"]).dt.to_period("M").astype(str)
    return (
        df.groupby("Mês")["Valor"]
        .sum()
        .reset_index()
        .sort_values("Mês")
    )