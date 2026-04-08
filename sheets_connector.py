"""
Conector Google Sheets — Terra Santa
Persistência de dados na cloud via Google Sheets.
"""

import pandas as pd
import streamlit as st
from pathlib import Path


def _modo_cloud() -> bool:
    try:
        _ = st.secrets["gcp_service_account"]
        return True
    except Exception:
        return False


def _get_client():
    import gspread
    from google.oauth2.service_account import Credentials
    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]), scopes=SCOPES
    )
    return gspread.authorize(creds)


def _get_sheet(worksheet_key: str):
    gc  = _get_client()
    sid = st.secrets["google_sheets"]["spreadsheet_id"]
    nome= st.secrets["google_sheets"][worksheet_key]
    sh  = gc.open_by_key(sid)
    try:
        return sh.worksheet(nome)
    except Exception:
        return sh.add_worksheet(title=nome, rows=2000, cols=20)


def ler_cerebro(arquivo_local: Path) -> pd.DataFrame:
    if _modo_cloud():
        try:
            ws   = _get_sheet("worksheet_cerebro")
            data = ws.get_all_records()
            return pd.DataFrame(data) if data else pd.DataFrame()
        except Exception as e:
            st.warning(f"Google Sheets (leitura cérebro): {e}")
    if arquivo_local.exists():
        return pd.read_csv(arquivo_local)
    return pd.DataFrame()


def salvar_cerebro(df: pd.DataFrame, arquivo_local: Path) -> None:
    df.to_csv(arquivo_local, index=False, encoding="utf-8-sig")
    if _modo_cloud():
        try:
            ws = _get_sheet("worksheet_cerebro")
            ws.clear()
            ws.update([df.columns.tolist()] + df.astype(str).values.tolist())
        except Exception as e:
            st.warning(f"Google Sheets (salvar cérebro): {e}")


def ler_vendas_raw(arquivo_local: Path) -> pd.DataFrame:
    if _modo_cloud():
        try:
            ws   = _get_sheet("worksheet_vendas")
            data = ws.get_all_records()
            if data:
                df = pd.DataFrame(data)
                df["Data"] = pd.to_datetime(df["Data"])
                return df
        except Exception:
            pass
    if arquivo_local.exists():
        return pd.read_csv(arquivo_local, parse_dates=["Data"])
    return pd.DataFrame()


def salvar_vendas_raw(df: pd.DataFrame, arquivo_local: Path) -> None:
    df.to_csv(arquivo_local, index=False)
    if _modo_cloud():
        try:
            ws = _get_sheet("worksheet_vendas")
            ws.clear()
            df_str = df.copy()
            df_str["Data"] = df_str["Data"].astype(str)
            ws.update([df_str.columns.tolist()] + df_str.astype(str).values.tolist())
        except Exception as e:
            st.warning(f"Google Sheets (salvar vendas): {e}")
