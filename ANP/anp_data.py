import os
import zipfile
import io
from datetime import datetime, date, timedelta
from pathlib import Path

import httpx
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

CAMINHO_CACHE = Path(os.getenv("CAMINHO_CACHE", "D:\\14 -Github\\01 teste\\TozaHome"))
ARQUIVO_CACHE = CAMINHO_CACHE / "diesel_curitiba.parquet"
TIMEOUT = 15

URL_ULTIMAS_4_SEMANAS = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/"
    "dados-abertos/arquivos/shpc/qus/ultimas-4-semanas-diesel-gnv.csv"
)

BASE_URL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/"
    "dados-abertos/arquivos/shpc"
)


def _url_mensal(ano: int, mes: int) -> str:
    if ano >= 2026:
        ext = "xlsx" if mes >= 4 else "csv"
        return f"{BASE_URL}/dsan/{ano}/{mes:02d}-dados-abertos-precos-diesel-gnv.{ext}"
    return f"{BASE_URL}/dsan/{ano}/precos-diesel-gnv-{mes:02d}.csv"


def _url_semestral(ano: int, semestre: int) -> str:
    ext = "zip" if ano >= 2025 else "csv"
    return f"{BASE_URL}/dsas/ca/ca-{ano}-{semestre:02d}.{ext}"


def baixar(url: str) -> bytes | None:
    try:
        with httpx.Client(timeout=TIMEOUT, follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()
            content = resp.content
        if url.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                return z.read(z.namelist()[0])
        return content
    except Exception:
        return None


def ler(conteudo: bytes, url: str = "") -> pd.DataFrame:
    if url.endswith(".xlsx"):
        df = pd.read_excel(io.BytesIO(conteudo))
    else:
        df = pd.read_csv(
            io.BytesIO(conteudo),
            sep=";",
            encoding="utf-8-sig",
            decimal=",",
            on_bad_lines="skip",
        )
    if "Valor de Venda" not in df.columns:
        return pd.DataFrame()
    df = df[df["Valor de Venda"].notna()].copy()
    df["Valor de Venda"] = (
        df["Valor de Venda"]
        .astype(str)
        .str.replace(",", ".", regex=False)
        .str.strip()
    )
    df["Valor de Venda"] = pd.to_numeric(df["Valor de Venda"], errors="coerce")
    df["Data da Coleta"] = pd.to_datetime(
        df["Data da Coleta"], dayfirst=True, errors="coerce"
    )
    return df


def processar(df: pd.DataFrame) -> pd.DataFrame:
    df = df[
        (df["Municipio"].str.strip().str.upper() == "CURITIBA")
        & (df["Produto"].str.strip().str.upper() == "DIESEL S10")
        & (df["Data da Coleta"].notna())
        & (df["Valor de Venda"].notna())
    ].copy()
    if df.empty:
        return pd.DataFrame()
    df["Semana"] = df["Data da Coleta"].dt.isocalendar().week.astype(int)
    df["Ano"] = df["Data da Coleta"].dt.isocalendar().year.astype(int)
    agg = (
        df.groupby(["Ano", "Semana"])
        .agg(
            preco_medio=("Valor de Venda", "mean"),
            preco_minimo=("Valor de Venda", "min"),
            preco_maximo=("Valor de Venda", "max"),
            desvio_padrao=("Valor de Venda", "std"),
            postes_pesquisados=("Revenda", "nunique"),
            coletas_realizadas=("Valor de Venda", "count"),
        )
        .reset_index()
    )
    agg["preco_medio"] = agg["preco_medio"].round(4)
    agg["preco_minimo"] = agg["preco_minimo"].round(4)
    agg["preco_maximo"] = agg["preco_maximo"].round(4)
    agg["desvio_padrao"] = agg["desvio_padrao"].round(4)
    agg["data_inicio"] = agg.apply(
        lambda r: _iso_to_date(int(r["Ano"]), int(r["Semana"]), 1), axis=1
    )
    agg["data_fim"] = agg.apply(
        lambda r: _iso_to_date(int(r["Ano"]), int(r["Semana"]), 7), axis=1
    )
    agg["periodo"] = agg.apply(
        lambda r: f"{r['data_inicio'].strftime('%d/%m/%Y')} a "
        f"{r['data_fim'].strftime('%d/%m/%Y')}",
        axis=1,
    )
    agg = agg.sort_values(["Ano", "Semana"], ascending=False).reset_index(drop=True)
    return agg


def _iso_to_date(ano: int, semana: int, dia_semana: int) -> date:
    d = datetime(ano, 1, 4)
    d = d - timedelta(days=d.isoweekday() - 1)
    d = d + timedelta(weeks=semana - 1, days=dia_semana - 1)
    return d.date()


def _buscar_ultimas_4_semanas() -> pd.DataFrame:
    content = baixar(URL_ULTIMAS_4_SEMANAS)
    if content is None:
        return pd.DataFrame()
    return processar(ler(content, URL_ULTIMAS_4_SEMANAS))


def _buscar_mensais() -> pd.DataFrame:
    dfs = []
    hoje = date.today()
    for ano in range(2023, hoje.year + 1):
        mes_fim = hoje.month if ano == hoje.year else 12
        for mes in range(1, mes_fim + 1):
            url = _url_mensal(ano, mes)
            content = baixar(url)
            if content is not None:
                dfs.append(processar(ler(content, url)))
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True)


def _buscar_semestrais() -> pd.DataFrame:
    dfs = []
    for ano in range(2004, 2023):
        for semestre in [1, 2]:
            url = _url_semestral(ano, semestre)
            content = baixar(url)
            if content is not None:
                dfs.append(processar(ler(content, url)))
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True)


def atualizar_cache() -> pd.DataFrame:
    dfs = []
    df_4s = _buscar_ultimas_4_semanas()
    if not df_4s.empty:
        dfs.append(df_4s)
    df_mensais = _buscar_mensais()
    if not df_mensais.empty:
        dfs.append(df_mensais)
    df_semestrais = _buscar_semestrais()
    if not df_semestrais.empty:
        dfs.append(df_semestrais)
    if not dfs:
        return pd.DataFrame()
    df_final = pd.concat(dfs, ignore_index=True)
    df_final = df_final.drop_duplicates(subset=["Ano", "Semana"])
    df_final = df_final.sort_values(["Ano", "Semana"], ascending=False).reset_index(
        drop=True
    )
    CAMINHO_CACHE.mkdir(parents=True, exist_ok=True)
    df_final.to_parquet(ARQUIVO_CACHE, index=False)
    return df_final


def carregar_cache() -> pd.DataFrame:
    if ARQUIVO_CACHE.exists():
        try:
            return pd.read_parquet(ARQUIVO_CACHE)
        except Exception:
            return pd.DataFrame()
    return pd.DataFrame()


def preco_ultima_semana() -> dict | None:
    df = _buscar_ultimas_4_semanas()
    if df.empty:
        return None
    row = df.iloc[0].to_dict()
    return {
        "municipio": "CURITIBA",
        "estado": "PR",
        "produto": "OLEO DIESEL S10",
        "unidade": "R$/l",
        "preco_medio": round(row["preco_medio"], 2),
        "preco_minimo": round(row["preco_minimo"], 2),
        "preco_maximo": round(row["preco_maximo"], 2),
        "desvio_padrao": round(row.get("desvio_padrao", 0), 2),
        "total_postes": int(row.get("postes_pesquisados", 0)),
        "total_coletas": int(row.get("coletas_realizadas", 0)),
        "periodo": row["periodo"],
        "data_inicio": str(row["data_inicio"]),
        "data_fim": str(row["data_fim"]),
        "fonte": "ANP - Agencia Nacional do Petroleo",
        "atualizado_em": datetime.now().isoformat(timespec="seconds"),
    }


def preco_historico(
    data_inicio: str | None = None, data_fim: str | None = None
) -> list[dict]:
    df = carregar_cache()
    if df.empty:
        df = atualizar_cache()
    if df.empty:
        return []
    if data_inicio:
        df = df[df["data_inicio"].astype("datetime64[ns]") >= pd.Timestamp(data_inicio)]
    if data_fim:
        df = df[df["data_fim"].astype("datetime64[ns]") <= pd.Timestamp(data_fim)]
    registros = []
    for _, row in df.iterrows():
        registros.append(
            {
                "periodo": row["periodo"],
                "data_inicio": str(row["data_inicio"]),
                "data_fim": str(row["data_fim"]),
                "preco_medio": round(row["preco_medio"], 2),
                "preco_minimo": round(row["preco_minimo"], 2),
                "preco_maximo": round(row["preco_maximo"], 2),
                "postes_pesquisados": int(row["postes_pesquisados"]),
                "coletas_realizadas": int(row["coletas_realizadas"]),
            }
        )
    return registros
