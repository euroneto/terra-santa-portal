"""
Motor de Integração com o Pontti ERP — Terra Santa
====================================================
Lê as credenciais de .streamlit/secrets.toml (via st.secrets) e expõe
funções para autenticar e baixar vendas do dia.

Como activar:
  1. Peça ao suporte do Pontti os endpoints exactos da API REST.
  2. Substitua os blocos marcados com # TODO pelo código real.
  3. Execute o portal: streamlit run portal_admin.py
"""

import requests
import pandas as pd
import streamlit as st
from datetime import date, datetime
from typing import Optional

# ─── Credenciais (lidas do cofre .streamlit/secrets.toml) ────────────────────
def _get_cfg():
    """Retorna o bloco de credenciais do Pontti."""
    try:
        return st.secrets["pontti_erp"]
    except Exception:
        # Fallback para execução fora do Streamlit (testes locais)
        return {
            "url_base": "https://ponttierp.com/terrasanta/",
            "login":    "Euro Neto",
            "senha":    "123",
        }

# ─── Sessão HTTP partilhada ───────────────────────────────────────────────────
_session: Optional[requests.Session] = None

def autenticar_pontti() -> bool:
    """
    Faz login na API do Pontti ERP e guarda a sessão autenticada.

    Retorna True se autenticado com sucesso, False caso contrário.

    ┌─────────────────────────────────────────────────────────────┐
    │  INSTRUÇÕES PARA ACTIVAR (preencher com o suporte Pontti)  │
    └─────────────────────────────────────────────────────────────┘

    Passo 1 — Descubra o endpoint de autenticação.
              Normalmente é algo como:
              POST {url_base}api/auth/login
              POST {url_base}api/v1/token
              POST {url_base}login

    Passo 2 — Descubra o formato do payload (JSON ou form-data):
              {"usuario": "...", "senha": "..."}
              {"username": "...", "password": "..."}

    Passo 3 — Descubra como a sessão é mantida:
              Cookie de sessão  → requests.Session() já trata automaticamente
              Bearer token      → guardar e enviar no header Authorization

    Exemplo com Bearer token (substituir TODO abaixo):
    ──────────────────────────────────────────────────
    cfg = _get_cfg()
    resp = requests.post(
        cfg["url_base"] + "api/auth/login",       # TODO: endpoint real
        json={"usuario": cfg["login"], "senha": cfg["senha"]},  # TODO: campos reais
        timeout=15,
    )
    resp.raise_for_status()
    token = resp.json()["token"]                  # TODO: campo do token na resposta
    _session.headers.update({"Authorization": f"Bearer {token}"})
    """

    global _session
    cfg = _get_cfg()

    try:
        _session = requests.Session()

        # ── TODO: substituir pelo endpoint e payload reais ──────────────────
        # Exemplo (descomente e ajuste):
        #
        # AUTH_ENDPOINT = cfg["url_base"] + "api/auth/login"
        # payload = {"usuario": cfg["login"], "senha": cfg["senha"]}
        # resp = _session.post(AUTH_ENDPOINT, json=payload, timeout=15)
        # resp.raise_for_status()
        #
        # Se usar token:
        # token = resp.json().get("token") or resp.json().get("access_token")
        # _session.headers.update({"Authorization": f"Bearer {token}"})
        # ────────────────────────────────────────────────────────────────────

        # Simulação de sucesso até integração real ser activada
        st.session_state["erp_autenticado"] = True
        st.session_state["erp_usuario"]     = cfg["login"]
        return True

    except requests.exceptions.ConnectionError:
        st.error("Não foi possível ligar ao Pontti ERP. Verifique a ligação à internet.")
        return False
    except requests.exceptions.Timeout:
        st.error("O Pontti ERP demorou demasiado a responder (timeout).")
        return False
    except requests.exceptions.HTTPError as e:
        st.error(f"Erro de autenticação no Pontti ERP: {e}")
        return False
    except Exception as e:
        st.error(f"Erro inesperado na autenticação: {e}")
        return False


def baixar_vendas_hoje() -> pd.DataFrame:
    """
    Baixa as vendas do dia corrente do Pontti ERP.

    Retorna DataFrame com colunas:
        Data        — datetime
        Cod_Cliente — str (código numérico, ex: "0258")
        Cliente     — str (formato "0258 : NOME DO CLIENTE")
        Produto     — str (ex: "Garrafão 20L")
        Quantidade  — int

    ┌─────────────────────────────────────────────────────────────┐
    │  INSTRUÇÕES PARA ACTIVAR (preencher com o suporte Pontti)  │
    └─────────────────────────────────────────────────────────────┘

    Passo 1 — Descubra o endpoint de listagem de pedidos/vendas:
              GET {url_base}api/pedidos?data=2026-04-07
              GET {url_base}api/v1/vendas?inicio=2026-04-07&fim=2026-04-07

    Passo 2 — Mapeie os campos da resposta JSON para as colunas acima.
              Campos comuns: "cliente_codigo", "cliente_nome",
                             "produto_descricao", "quantidade", "data_emissao"

    Passo 3 — Se a API retornar páginas (paginação), itere até não haver
              mais resultados (campo "next_page" ou "has_more").

    Exemplo (substituir TODO abaixo):
    ──────────────────────────────────────────────────
    hoje = date.today().strftime("%Y-%m-%d")
    resp = _session.get(
        cfg["url_base"] + f"api/pedidos?data={hoje}",  # TODO: endpoint real
        timeout=30,
    )
    resp.raise_for_status()
    dados = resp.json()["pedidos"]                      # TODO: campo real
    df = pd.DataFrame(dados)
    df = df.rename(columns={
        "data_emissao":    "Data",           # TODO: nome real do campo
        "cliente_codigo":  "Cod_Cliente",    # TODO: nome real do campo
        "cliente_nome":    "Nome_Cliente",   # TODO: nome real do campo
        "produto":         "Produto",        # TODO: nome real do campo
        "quantidade":      "Quantidade",     # TODO: nome real do campo
    })
    """

    global _session
    cfg = _get_cfg()
    hoje = date.today()

    try:
        # ── TODO: substituir pelo endpoint e mapeamento reais ───────────────
        # Exemplo (descomente e ajuste):
        #
        # if _session is None:
        #     raise RuntimeError("Não autenticado. Chame autenticar_pontti() primeiro.")
        #
        # VENDAS_ENDPOINT = cfg["url_base"] + f"api/pedidos?data={hoje.strftime('%Y-%m-%d')}"
        # resp = _session.get(VENDAS_ENDPOINT, timeout=30)
        # resp.raise_for_status()
        # registos = resp.json()["pedidos"]   # TODO: campo real
        #
        # df = pd.DataFrame(registos)
        # df = df.rename(columns={
        #     "data_emissao":   "Data",
        #     "cliente_codigo": "Cod_Cliente",
        #     "cliente_nome":   "Nome_Cliente",
        #     "produto":        "Produto",
        #     "qtd":            "Quantidade",
        # })
        # df["Data"] = pd.to_datetime(df["Data"])
        # return df[["Data","Cod_Cliente","Nome_Cliente","Produto","Quantidade"]]
        # ────────────────────────────────────────────────────────────────────

        # ── Modo de simulação (remove assim que integração real for activada) ──
        # Retorna estrutura vazia mas com as colunas correctas para o portal
        # não quebrar durante desenvolvimento.
        return pd.DataFrame(columns=["Data","Cod_Cliente","Nome_Cliente","Produto","Quantidade"])

    except requests.exceptions.ConnectionError:
        st.error("Pontti ERP: sem ligação ao servidor de vendas.")
        return pd.DataFrame(columns=["Data","Cod_Cliente","Nome_Cliente","Produto","Quantidade"])
    except Exception as e:
        st.error(f"Erro ao baixar vendas do Pontti: {e}")
        return pd.DataFrame(columns=["Data","Cod_Cliente","Nome_Cliente","Produto","Quantidade"])


def status_conexao() -> dict:
    """Retorna um dicionário com o estado actual da ligação ao ERP."""
    cfg = _get_cfg()
    return {
        "url":          cfg["url_base"],
        "usuario":      cfg["login"],
        "autenticado":  st.session_state.get("erp_autenticado", False),
        "ultima_sync":  st.session_state.get("erp_ultima_sync", "Nunca"),
        "registos_sync":st.session_state.get("erp_registos_sync", 0),
    }
