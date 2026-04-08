"""
Portal Administrativo Terra Santa — v2.0
Integração Pontti ERP + Inteligência Preditiva de Retenção
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import date, datetime
from urllib.parse import quote
import erp_connector as erp
import sheets_connector as sheets

# ─── Configuração global ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="Terra Santa · Portal Admin",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR            = Path(__file__).parent
ARQUIVO_CEREBRO     = BASE_DIR / "padrao_clientes_avancado.csv"
ARQUIVO_VENDAS_RAW  = BASE_DIR / "_vendas_acumuladas.csv"
SENHA_CORRETA       = "TerraSanta2026"
LIMIAR_FUGA         = 1.30
MIN_COMPRAS         = 3
LIMIAR_QUEDA_PUXADA = 0.70
DIAS_SEMANA         = {0:"Segunda-feira",1:"Terça-feira",2:"Quarta-feira",
                       3:"Quinta-feira",4:"Sexta-feira",5:"Sábado",6:"Domingo"}

# Paleta de cores Terra Santa
COR_VERDE   = "#2ecc71"
COR_AZUL    = "#2e86c1"
COR_AZUL_ESC= "#0d2d4a"
COR_VERMELHO= "#c0392b"
COR_LARANJA = "#e67e22"
COR_AMARELO = "#d4ac0d"

# ─── CSS ─────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
  [data-testid="stSidebar"] {{background:{COR_AZUL_ESC};}}
  [data-testid="stSidebar"] * {{color:#e8f4fd !important;}}
  [data-testid="stSidebar"] .stRadio label {{
    font-size:15px; padding:6px 0; cursor:pointer;
  }}
  .metric-card {{
    background:#fff; border-radius:10px; padding:18px 20px;
    box-shadow:0 2px 8px rgba(0,0,0,.08); text-align:center;
  }}
  .metric-card .val  {{font-size:2.2rem; font-weight:800;}}
  .metric-card .lbl  {{font-size:0.75rem; color:#888; text-transform:uppercase;
                       letter-spacing:1px; margin-top:2px;}}
  .wapp-btn {{
    display:inline-block; background:#25D366; color:#fff !important;
    padding:8px 16px; border-radius:8px; font-weight:600; font-size:13px;
    text-decoration:none; margin:4px 0;
  }}
  .wapp-btn:hover {{background:#128C7E;}}
  .erp-status-ok  {{color:#27ae60; font-weight:700;}}
  .erp-status-err {{color:#c0392b; font-weight:700;}}
  .section-hdr {{
    font-size:1.1rem; font-weight:700; padding:8px 16px;
    border-radius:8px; margin-bottom:10px; display:inline-block;
  }}
  .fuga-hdr  {{background:#fadbd8; color:#922b21;}}
  .queda-hdr {{background:#fdebd0; color:#784212;}}
</style>
""", unsafe_allow_html=True)

# ─── Funções de negócio ───────────────────────────────────────────────────────

def calcular_metricas(df_vendas: pd.DataFrame) -> pd.DataFrame:
    resultados = []
    for cod, grupo in df_vendas.groupby("Cod_Cliente"):
        grupo = grupo.sort_values("Data")
        n = len(grupo)
        if n <= MIN_COMPRAS:
            continue
        nome = grupo["Nome_Cliente"].iloc[-1]
        datas = grupo["Data"].values
        intervalos = np.diff(datas).astype("timedelta64[D]").astype(int)
        if len(intervalos) == 0:
            continue
        ciclo_medio  = round(float(np.mean(intervalos)), 1)
        volume_medio = round(grupo["Qtd_Confirmados"].mean(), 1)
        dia_fav      = DIAS_SEMANA[grupo["Data"].dt.dayofweek.value_counts().idxmax()]
        media_rec    = round(float(np.mean(intervalos[-3:])) if len(intervalos) >= 3
                             else float(np.mean(intervalos)), 1)
        risco        = "Alto" if ciclo_medio > 0 and media_rec >= ciclo_medio * LIMIAR_FUGA else "Baixo"
        ultima       = grupo["Data"].max()
        proxima      = ultima + pd.Timedelta(days=max(1, int(ciclo_medio)))
        resultados.append({
            "Cod_Cliente": cod, "Nome_Cliente": nome, "Total_Compras": n,
            "Ciclo_Medio_Dias": ciclo_medio, "Media_Recente_Dias": media_rec,
            "Volume_Medio_Garrafoes": volume_medio, "Dia_Favorito": dia_fav,
            "Ultima_Compra": ultima.strftime("%d/%m/%Y"),
            "Proxima_Prevista": proxima.strftime("%d/%m/%Y"),
            "Risco_Fuga": risco,
        })
    return pd.DataFrame(resultados)


def atualizar_cerebro_erp(df_erp: pd.DataFrame) -> pd.DataFrame:
    """Converte o formato ERP, faz merge com histórico e recalcula cérebro."""
    df_erp = df_erp.copy()
    if "Quantidade" in df_erp.columns and "Qtd_Confirmados" not in df_erp.columns:
        df_erp["Qtd_Confirmados"] = df_erp["Quantidade"]
    if "Data" in df_erp.columns:
        df_erp["Data"] = pd.to_datetime(df_erp["Data"])

    cols_needed = ["Data","Cod_Cliente","Nome_Cliente","Qtd_Confirmados"]
    df_erp_clean = df_erp[[c for c in cols_needed if c in df_erp.columns]].dropna()

    df_hist    = sheets.ler_vendas_raw(ARQUIVO_VENDAS_RAW)
    df_combined = pd.concat([df_hist, df_erp_clean], ignore_index=True)
    df_combined = df_combined.drop_duplicates(subset=["Cod_Cliente","Data","Qtd_Confirmados"])
    sheets.salvar_vendas_raw(df_combined, ARQUIVO_VENDAS_RAW)

    cerebro = calcular_metricas(df_combined)
    cerebro_sorted = cerebro.sort_values("Risco_Fuga", ascending=False)
    sheets.salvar_cerebro(cerebro_sorted, ARQUIVO_CEREBRO)
    return cerebro_sorted


def carregar_cerebro() -> pd.DataFrame:
    df = sheets.ler_cerebro(ARQUIVO_CEREBRO)
    if df.empty:
        return pd.DataFrame()
    df["Proxima_dt"]  = pd.to_datetime(df["Proxima_Prevista"], format="%d/%m/%Y")
    df["Dias_Atraso"] = (pd.Timestamp(date.today()) - df["Proxima_dt"]).dt.days
    df["Nivel_Alerta"]= df.apply(_nivel, axis=1)
    df["Garrafoes_Risco"] = (
        df["Dias_Atraso"].clip(lower=0) *
        (df["Volume_Medio_Garrafoes"] / df["Ciclo_Medio_Dias"].replace(0,1))
    ).round(0).astype(int)
    return df


def _nivel(row) -> str:
    d, r = row["Dias_Atraso"], row["Risco_Fuga"]
    if d > 0 and r == "Alto":     return "CRÍTICO"
    if d > 0:                     return "URGENTE"
    if r == "Alto" and abs(d) <= row["Ciclo_Medio_Dias"] * 0.5: return "URGENTE"
    if -3 <= d <= 0:              return "ATENÇÃO"
    if -7 <= d < -3:              return "MONITORAR"
    return "OK"


def _cor_nivel(n):
    return {"CRÍTICO":"#fadbd8","URGENTE":"#fdebd0",
            "ATENÇÃO":"#fef9e7","MONITORAR":"#d6eaf8","OK":"#d5f5e3"}.get(n,"#fff")


def wapp_link(nome: str, dias: int, ciclo: float) -> str:
    msg = (f"Olá {nome.title().split()[0]}! Tudo bem? 😊\n"
           f"Aqui é da Água Mineral Terra Santa.\n"
           f"Notamos que faz {dias} dia(s) desde o seu último pedido "
           f"(o seu ciclo habitual é de {ciclo:.0f} dias).\n"
           f"Podemos agendar uma reposição para hoje?")
    return f"https://wa.me/?text={quote(msg)}"

# ─── LOGIN ────────────────────────────────────────────────────────────────────

for k, v in [("autenticado",False),("pagina","Visão Geral"),
             ("df_sync",None),("sync_ts",None)]:
    if k not in st.session_state:
        st.session_state[k] = v

if not st.session_state["autenticado"]:
    col_l, col_c, col_r = st.columns([1,1.2,1])
    with col_c:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.image("https://i.imgur.com/placeholder.png",
                 use_container_width=True) if False else None
        st.markdown(f"""
        <div style="text-align:center;padding:40px 36px;background:#fff;
             border-radius:14px;box-shadow:0 4px 24px rgba(0,0,0,.12)">
          <div style="font-size:3rem">💧</div>
          <div style="font-size:1.5rem;font-weight:800;color:{COR_AZUL_ESC}">
            Terra Santa</div>
          <div style="color:#888;font-size:.85rem;margin-bottom:24px">
            Portal Administrativo · Fonte Nathalya 1</div>
        </div>""", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        senha  = st.text_input("Senha de acesso", type="password",
                               placeholder="••••••••••••••")
        entrar = st.button("Entrar", use_container_width=True, type="primary")
        if entrar:
            if senha == SENHA_CORRETA:
                st.session_state["autenticado"] = True
                st.rerun()
            else:
                st.error("Senha incorreta.")
    st.stop()

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style="text-align:center;padding:16px 0 8px">
      <div style="font-size:2rem">💧</div>
      <div style="font-size:1.1rem;font-weight:800">Terra Santa</div>
      <div style="font-size:.75rem;opacity:.7">Fonte Nathalya 1</div>
    </div>""", unsafe_allow_html=True)
    st.markdown("---")

    pagina = st.radio(
        "Navegação",
        ["🏠  Visão Geral", "🛡️  Painel de Retenção", "🔗  Sincronização ERP"],
        label_visibility="collapsed",
    )
    st.session_state["pagina"] = pagina

    st.markdown("---")
    # Status ERP
    status = erp.status_conexao()
    st.markdown("**Pontti ERP**")
    if status["autenticado"]:
        st.markdown(f'<span class="erp-status-ok">● Ligado</span> — {status["usuario"]}',
                    unsafe_allow_html=True)
    else:
        st.markdown('<span class="erp-status-err">● Desligado</span>',
                    unsafe_allow_html=True)
    st.caption(f"Última sync: {status['ultima_sync']}")
    if status["registos_sync"]:
        st.caption(f"Registos: {status['registos_sync']}")

    st.markdown("---")
    df_cerebro = carregar_cerebro()
    if not df_cerebro.empty:
        csv_bytes = df_cerebro.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
        st.download_button("⬇️ Exportar Cérebro CSV", data=csv_bytes,
                           file_name=f"cerebro_{date.today():%Y%m%d}.csv",
                           mime="text/csv", use_container_width=True)

    st.markdown("---")
    if st.button("🔒 Terminar sessão", use_container_width=True):
        for k in ["autenticado","df_sync","sync_ts"]:
            st.session_state[k] = False if k=="autenticado" else None
        st.rerun()

    st.markdown(f"<div style='font-size:11px;opacity:.5;margin-top:8px'>"
                f"Hoje: {date.today():%d/%m/%Y}</div>", unsafe_allow_html=True)

# ─── PÁGINAS ──────────────────────────────────────────────────────────────────
pagina = st.session_state["pagina"]

# ══════════════════════════════════════════════════════════════════════════════
# PÁG 1 — VISÃO GERAL
# ══════════════════════════════════════════════════════════════════════════════
if pagina.startswith("🏠"):
    st.markdown(f"## 📊 Visão Geral — {date.today():%d/%m/%Y}")

    if df_cerebro.empty:
        st.info("Sem dados. Faça a primeira Sincronização ERP na aba correspondente.")
        st.stop()

    # ── KPIs ──────────────────────────────────────────────────────────────────
    contagem = df_cerebro["Nivel_Alerta"].value_counts()
    k1,k2,k3,k4,k5 = st.columns(5)
    for col, nivel, cor, icon in [
        (k1,"CRÍTICO", COR_VERMELHO,"🔴"),
        (k2,"URGENTE", COR_LARANJA, "🟠"),
        (k3,"ATENÇÃO",  COR_AMARELO, "🟡"),
        (k4,"MONITORAR",COR_AZUL,   "🔵"),
        (k5,"OK",       COR_VERDE,  "🟢"),
    ]:
        with col:
            n = int(contagem.get(nivel, 0))
            st.markdown(f"""<div class="metric-card">
              <div class="val" style="color:{cor}">{n}</div>
              <div class="lbl">{icon} {nivel}</div></div>""",
              unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Gráficos fila 1 ───────────────────────────────────────────────────────
    g1, g2 = st.columns(2)

    with g1:
        # Distribuição de níveis de alerta
        df_niv = df_cerebro["Nivel_Alerta"].value_counts().reset_index()
        df_niv.columns = ["Nível","Clientes"]
        ordem = ["CRÍTICO","URGENTE","ATENÇÃO","MONITORAR","OK"]
        cores = [COR_VERMELHO,COR_LARANJA,COR_AMARELO,COR_AZUL,COR_VERDE]
        df_niv["Nível"] = pd.Categorical(df_niv["Nível"], categories=ordem, ordered=True)
        df_niv = df_niv.sort_values("Nível")
        fig = px.bar(df_niv, x="Nível", y="Clientes", color="Nível",
                     color_discrete_sequence=cores,
                     title="Distribuição por Nível de Alerta",
                     template="plotly_white")
        fig.update_layout(showlegend=False, height=320,
                          margin=dict(t=40,b=10,l=10,r=10))
        st.plotly_chart(fig, use_container_width=True)

    with g2:
        # Risco de Fuga: Alto vs Baixo
        df_risco = df_cerebro["Risco_Fuga"].value_counts().reset_index()
        df_risco.columns = ["Risco","Clientes"]
        fig2 = px.pie(df_risco, names="Risco", values="Clientes",
                      color="Risco",
                      color_discrete_map={"Alto":COR_VERMELHO,"Baixo":COR_VERDE},
                      title="Risco de Fuga — Carteira Completa",
                      hole=0.45, template="plotly_white")
        fig2.update_layout(height=320, margin=dict(t=40,b=10,l=10,r=10))
        st.plotly_chart(fig2, use_container_width=True)

    # ── Gráficos fila 2 ───────────────────────────────────────────────────────
    g3, g4 = st.columns(2)

    with g3:
        # Top 15 clientes por volume médio
        top15 = (df_cerebro.nlargest(15,"Volume_Medio_Garrafoes")
                 [["Nome_Cliente","Volume_Medio_Garrafoes","Risco_Fuga"]])
        top15["Nome_curto"] = top15["Nome_Cliente"].str[:22]
        fig3 = px.bar(top15, x="Volume_Medio_Garrafoes", y="Nome_curto",
                      color="Risco_Fuga",
                      color_discrete_map={"Alto":COR_VERMELHO,"Baixo":COR_AZUL},
                      orientation="h",
                      title="Top 15 Clientes por Volume Médio (garrfs/pedido)",
                      labels={"Volume_Medio_Garrafoes":"Garrafões","Nome_curto":""},
                      template="plotly_white")
        fig3.update_layout(height=380, margin=dict(t=40,b=10,l=10,r=10),
                           showlegend=True,
                           legend=dict(title="Risco Fuga"))
        fig3.update_yaxes(autorange="reversed")
        st.plotly_chart(fig3, use_container_width=True)

    with g4:
        # Ciclo médio vs dias de atraso (scatter)
        df_sc = df_cerebro[df_cerebro["Dias_Atraso"] > -30].copy()
        df_sc["Nome_curto"] = df_sc["Nome_Cliente"].str[:20]
        fig4 = px.scatter(
            df_sc, x="Ciclo_Medio_Dias", y="Dias_Atraso",
            color="Nivel_Alerta", size="Volume_Medio_Garrafoes",
            hover_name="Nome_curto",
            color_discrete_map={"CRÍTICO":COR_VERMELHO,"URGENTE":COR_LARANJA,
                                 "ATENÇÃO":COR_AMARELO,"MONITORAR":COR_AZUL,"OK":COR_VERDE},
            title="Ciclo Médio vs Dias de Atraso (tamanho = volume)",
            labels={"Ciclo_Medio_Dias":"Ciclo Médio (dias)",
                    "Dias_Atraso":"Dias de Atraso","Nivel_Alerta":"Nível"},
            template="plotly_white",
        )
        fig4.add_hline(y=0, line_dash="dash", line_color="#aaa",
                       annotation_text="Linha de equilíbrio")
        fig4.update_layout(height=380, margin=dict(t=40,b=10,l=10,r=10))
        st.plotly_chart(fig4, use_container_width=True)

    # ── Próximas compras (timeline 7 dias) ────────────────────────────────────
    st.markdown("### 📅 Previsão de Compras — Próximos 7 Dias")
    df_prox = df_cerebro[
        (df_cerebro["Dias_Atraso"] >= -7) & (df_cerebro["Dias_Atraso"] <= 0)
    ].copy().sort_values("Dias_Atraso", ascending=False)

    if df_prox.empty:
        st.info("Nenhum cliente com compra prevista nos próximos 7 dias.")
    else:
        df_prox_exib = df_prox[["Nome_Cliente","Proxima_Prevista",
                                  "Dias_Atraso","Volume_Medio_Garrafoes",
                                  "Dia_Favorito","Risco_Fuga"]].rename(columns={
            "Nome_Cliente":"Cliente","Proxima_Prevista":"Previsão",
            "Dias_Atraso":"Em X dias","Volume_Medio_Garrafoes":"Vol. Médio",
            "Dia_Favorito":"Dia Favorito","Risco_Fuga":"Risco",
        })
        df_prox_exib["Em X dias"] = df_prox_exib["Em X dias"].abs()
        st.dataframe(df_prox_exib, use_container_width=True,
                     hide_index=True, height=300)

# ══════════════════════════════════════════════════════════════════════════════
# PÁG 2 — PAINEL DE RETENÇÃO
# ══════════════════════════════════════════════════════════════════════════════
elif pagina.startswith("🛡️"):
    st.markdown("## 🛡️ Painel de Retenção de Clientes")
    st.caption("Clientes em risco com acesso directo ao WhatsApp para contacto imediato.")

    if df_cerebro.empty:
        st.info("Sem dados. Faça a Sincronização ERP primeiro.")
        st.stop()

    # ── Filtros ───────────────────────────────────────────────────────────────
    col_f1, col_f2, _ = st.columns([1,1,2])
    with col_f1:
        niveis_sel = st.multiselect(
            "Filtrar por Nível",
            ["CRÍTICO","URGENTE","ATENÇÃO","MONITORAR","OK"],
            default=["CRÍTICO","URGENTE"],
        )
    with col_f2:
        risco_sel = st.multiselect(
            "Risco de Fuga",
            ["Alto","Baixo"],
            default=["Alto","Baixo"],
        )

    df_ret = df_cerebro[
        df_cerebro["Nivel_Alerta"].isin(niveis_sel) &
        df_cerebro["Risco_Fuga"].isin(risco_sel)
    ].sort_values(["Nivel_Alerta","Dias_Atraso"], ascending=[True,False])

    st.markdown(f"**{len(df_ret)} clientes** correspondem aos filtros.")
    st.markdown("---")

    if df_ret.empty:
        st.success("Nenhum cliente nestes filtros.")
    else:
        for _, row in df_ret.iterrows():
            cor  = _cor_nivel(row["Nivel_Alerta"])
            dias = int(row["Dias_Atraso"])
            atraso_txt = (f"**{dias} dias atrasado**" if dias > 0
                          else f"compra prevista em {abs(dias)} dia(s)")
            fuga_badge = (" 🚨 **FUGA ALTO**" if row["Risco_Fuga"]=="Alto" else "")

            with st.container():
                st.markdown(f"""
                <div style="background:{cor};border-radius:8px;padding:12px 16px;
                     margin-bottom:8px;border-left:4px solid
                     {'#c0392b' if row['Nivel_Alerta']=='CRÍTICO' else
                      '#e67e22' if row['Nivel_Alerta']=='URGENTE' else '#d4ac0d'}">
                  <div style="font-weight:700;font-size:14px">
                    {row['Nivel_Alerta']} — {row['Nome_Cliente']}{fuga_badge}
                  </div>
                  <div style="font-size:12px;color:#555;margin-top:2px">
                    Última compra: {row['Ultima_Compra']} &nbsp;|&nbsp;
                    {atraso_txt} &nbsp;|&nbsp;
                    Ciclo: {row['Ciclo_Medio_Dias']:.1f} dias &nbsp;|&nbsp;
                    Vol. médio: {int(row['Volume_Medio_Garrafoes'])} garrfs &nbsp;|&nbsp;
                    Dia favorito: {row['Dia_Favorito']}
                  </div>
                </div>
                """, unsafe_allow_html=True)

                link = wapp_link(row["Nome_Cliente"], dias, row["Ciclo_Medio_Dias"])
                st.markdown(
                    f'<a href="{link}" target="_blank" class="wapp-btn">'
                    f'💬 Abrir WhatsApp — {row["Nome_Cliente"].split()[0].title()}</a>',
                    unsafe_allow_html=True,
                )
                st.markdown("<hr style='margin:4px 0 12px'>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PÁG 3 — SINCRONIZAÇÃO ERP
# ══════════════════════════════════════════════════════════════════════════════
elif pagina.startswith("🔗"):
    st.markdown("## 🔗 Sincronização com Pontti ERP")

    # ── Status da ligação ─────────────────────────────────────────────────────
    status = erp.status_conexao()
    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        st.markdown(f"""<div class="metric-card">
          <div class="val" style="font-size:1.4rem">
            {'✅ Ligado' if status['autenticado'] else '❌ Desligado'}</div>
          <div class="lbl">Estado ERP</div></div>""", unsafe_allow_html=True)
    with col_s2:
        st.markdown(f"""<div class="metric-card">
          <div class="val" style="font-size:1.1rem">{status['url']}</div>
          <div class="lbl">Servidor</div></div>""", unsafe_allow_html=True)
    with col_s3:
        st.markdown(f"""<div class="metric-card">
          <div class="val" style="font-size:1.1rem">{status['ultima_sync']}</div>
          <div class="lbl">Última Sincronização</div></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Aviso TODO ────────────────────────────────────────────────────────────
    st.info(
        "🔧 **Integração em configuração.** "
        "O conector `erp_connector.py` está pronto — aguarda apenas os endpoints "
        "reais da API do Pontti. Quando os tiver, abra o ficheiro e siga as "
        "instruções nos blocos `# TODO`."
    )

    # ── Botão de sincronização ────────────────────────────────────────────────
    st.markdown("### Sincronizar Dados")
    col_btn, _ = st.columns([1,2])
    with col_btn:
        sincronizar = st.button(
            "🔄  Sincronizar Vendas com Pontti ERP",
            use_container_width=True,
            type="primary",
        )

    if sincronizar:
        with st.spinner("A ligar ao Pontti ERP..."):
            autenticado = erp.autenticar_pontti()

        if autenticado:
            with st.spinner("A baixar vendas do dia..."):
                df_vendas = erp.baixar_vendas_hoje()

            if df_vendas.empty:
                st.warning(
                    "O Pontti ERP devolveu 0 registos para hoje. "
                    "Isto é esperado enquanto a integração real não estiver activa. "
                    "Os endpoints precisam de ser configurados em `erp_connector.py`."
                )
            else:
                with st.spinner("A actualizar o Cérebro..."):
                    cerebro = atualizar_cerebro_erp(df_vendas)

                st.session_state["sync_ts"] = datetime.now().strftime("%d/%m/%Y %H:%M")
                st.session_state["erp_ultima_sync"]    = st.session_state["sync_ts"]
                st.session_state["erp_registos_sync"]  = len(df_vendas)

                st.success(
                    f"✅ Sincronização concluída! "
                    f"{len(df_vendas)} registos processados. "
                    f"Cérebro actualizado com {len(cerebro)} clientes."
                )
                st.rerun()

    # ── Log de configuração ────────────────────────────────────────────────────
    with st.expander("📋 Guia de Configuração da API Pontti"):
        st.markdown("""
**Passos para activar a integração real:**

1. **Contacte o suporte Pontti** e peça:
   - O endpoint de autenticação (ex: `POST /api/auth/login`)
   - O endpoint de listagem de pedidos (ex: `GET /api/pedidos?data=YYYY-MM-DD`)
   - O formato do payload de login e dos campos da resposta

2. **Abra `erp_connector.py`** e localize os blocos `# TODO`

3. **Substitua** o código de simulação pelo código real fornecido pelo Pontti

4. **Teste** clicando novamente em "Sincronizar Vendas com Pontti ERP"

**Credenciais configuradas** (em `.streamlit/secrets.toml`):
- URL: `https://ponttierp.com/terrasanta/`
- Utilizador: `Euro Neto`
- Senha: `***` (protegida pelo cofre)
        """)

    # ── Injectar dados de teste manuais ───────────────────────────────────────
    with st.expander("🧪 Injectar Dados de Teste (sem ERP)"):
        st.markdown("Enquanto a API não está activa, pode testar o sistema manualmente:")
        arquivo_teste = st.file_uploader(
            "Carregar CSV de vendas (formato Terra Santa, ignora primeiras 10 linhas)",
            type=["csv"],
            key="upload_teste",
        )
        if arquivo_teste:
            from io import StringIO
            conteudo = arquivo_teste.read().decode("utf-8-sig")
            linhas   = conteudo.splitlines()
            corpo    = "\n".join(linhas[10:])
            df_raw   = pd.read_csv(StringIO(corpo), header=0)
            df_raw.columns = ["Lanc","Data","Cliente","Valor_Unit","Qtd_Confirmados",
                               "Qtd_Faturado","Creditos","Qtd_Envasado","Total",
                               "Valor_Recebido","NF"]
            df_raw = df_raw.dropna(subset=["Data","Cliente"])
            df_raw = df_raw[df_raw["Data"].str.match(r"\d{2}/\d{2}/\d{4}", na=False)]
            df_raw["Data"] = pd.to_datetime(df_raw["Data"], format="%d/%m/%Y")
            df_raw["Qtd_Confirmados"] = pd.to_numeric(
                df_raw["Qtd_Confirmados"].astype(str).str.replace(",","."), errors="coerce"
            )
            df_raw["Cod_Cliente"]  = df_raw["Cliente"].str.extract(r"^(\d+)")
            df_raw["Nome_Cliente"] = df_raw["Cliente"].str.extract(r"^\d+\s*:\s*(.+)$")
            df_raw = df_raw.dropna(subset=["Cod_Cliente","Qtd_Confirmados"])

            df_map = df_raw[["Data","Cod_Cliente","Nome_Cliente","Qtd_Confirmados"]].copy()
            df_map.rename(columns={"Qtd_Confirmados":"Quantidade"}, inplace=True)
            df_map["Produto"] = "Garrafão"

            with st.spinner("A processar e actualizar Cérebro..."):
                cerebro = atualizar_cerebro_erp(
                    df_map.rename(columns={"Quantidade":"Qtd_Confirmados"})
                )
            st.success(f"✅ {len(df_raw)} registos injectados. Cérebro actualizado com {len(cerebro)} clientes.")
            st.rerun()
