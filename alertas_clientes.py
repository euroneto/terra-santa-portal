"""
Sistema de Alertas Automáticos por Cliente — Terra Santa
Lê padrao_clientes_avancado.csv e gera alertas de prioridade com base em:
  - Dias de atraso em relação à próxima compra prevista
  - Risco de Fuga detectado pelo cérebro avançado
  - Volume médio (impacto financeiro do silêncio do cliente)
Saídas: alertas_clientes.csv + alertas_clientes.html
"""

import pandas as pd
from datetime import date
from pathlib import Path

# --- Configuração ---
HOJE = date.today()
ARQUIVO_ENTRADA = Path(r"C:\Users\euron\Downloads\terra-santa-automacao\padrao_clientes_avancado.csv")
ARQUIVO_CSV     = Path(r"C:\Users\euron\Downloads\terra-santa-automacao\alertas_clientes.csv")
ARQUIVO_HTML    = Path(r"C:\Users\euron\Downloads\terra-santa-automacao\alertas_clientes.html")

# Regras de nível de alerta
# CRITICO  : atrasado E risco alto
# URGENTE  : atrasado OU risco alto com atraso parcial (>50% do ciclo)
# ATENCAO  : próximos 3 dias
# MONITORAR: próximos 7 dias
# OK       : sem urgência

def calcular_nivel(row):
    dias_atraso = row["Dias_Atraso"]
    risco = row["Risco_Fuga"]

    if dias_atraso > 0 and risco == "Alto":
        return "CRITICO"
    if dias_atraso > 0:
        return "URGENTE"
    if risco == "Alto" and abs(dias_atraso) <= row["Ciclo_Medio_Dias"] * 0.5:
        return "URGENTE"
    if -3 <= dias_atraso <= 0:
        return "ATENCAO"
    if -7 <= dias_atraso < -3:
        return "MONITORAR"
    return "OK"

def nivel_para_ordem(nivel):
    return {"CRITICO": 0, "URGENTE": 1, "ATENCAO": 2, "MONITORAR": 3, "OK": 4}.get(nivel, 5)

def nivel_para_emoji(nivel):
    return {"CRITICO": "🔴", "URGENTE": "🟠", "ATENCAO": "🟡", "MONITORAR": "🔵", "OK": "🟢"}.get(nivel, "")

def nivel_para_simbolo(nivel):
    return {"CRITICO": "[!!!]", "URGENTE": "[!! ]", "ATENCAO": "[!  ]", "MONITORAR": "[ . ]", "OK": "[ OK]"}.get(nivel, "")

# --- Leitura ---
df = pd.read_csv(ARQUIVO_ENTRADA)
df["Proxima_Prevista"] = pd.to_datetime(df["Proxima_Prevista"], format="%d/%m/%Y")
df["Ultima_Compra"]    = pd.to_datetime(df["Ultima_Compra"],    format="%d/%m/%Y")

# Dias de atraso: positivo = já passou da data prevista
df["Dias_Atraso"] = (pd.Timestamp(HOJE) - df["Proxima_Prevista"]).dt.days

# Estimativa de perda (dias em atraso × volume médio diário aproximado)
# volume médio diário = volume médio por pedido / ciclo médio
df["Vol_Diario"]     = df["Volume_Medio_Garrafoes"] / df["Ciclo_Medio_Dias"].replace(0, 1)
df["Garrafoes_Risco"] = (df["Dias_Atraso"].clip(lower=0) * df["Vol_Diario"]).round(0).astype(int)

df["Nivel_Alerta"] = df.apply(calcular_nivel, axis=1)
df["Prioridade"]   = df["Nivel_Alerta"].map(nivel_para_ordem)
df = df.sort_values(["Prioridade", "Dias_Atraso"], ascending=[True, False])

# --- CSV ---
colunas_csv = [
    "Nivel_Alerta", "Cod_Cliente", "Nome_Cliente",
    "Ultima_Compra", "Proxima_Prevista", "Dias_Atraso",
    "Ciclo_Medio_Dias", "Volume_Medio_Garrafoes", "Garrafoes_Risco",
    "Dia_Favorito", "Risco_Fuga", "Total_Compras"
]
df[colunas_csv].to_csv(ARQUIVO_CSV, index=False, encoding="utf-8-sig",
                        date_format="%d/%m/%Y")

# --- Relatório terminal ---
print(f"\n{'='*60}")
print(f"  ALERTAS TERRA SANTA — {HOJE.strftime('%d/%m/%Y')}")
print(f"{'='*60}")

contagem = df["Nivel_Alerta"].value_counts()
for nivel in ["CRITICO", "URGENTE", "ATENCAO", "MONITORAR", "OK"]:
    n = contagem.get(nivel, 0)
    if n:
        print(f"  {nivel_para_simbolo(nivel)}  {nivel:<10}: {n} clientes")

for nivel in ["CRITICO", "URGENTE", "ATENCAO"]:
    grupo = df[df["Nivel_Alerta"] == nivel]
    if grupo.empty:
        continue
    print(f"\n--- {nivel_para_simbolo(nivel)} {nivel} ---")
    for _, r in grupo.iterrows():
        atraso_txt = f"{r['Dias_Atraso']} dias atrasado" if r['Dias_Atraso'] > 0 else f"em {abs(int(r['Dias_Atraso']))} dias"
        fuga_txt   = " | FUGA ALTO" if r["Risco_Fuga"] == "Alto" else ""
        print(f"  {r['Nome_Cliente'][:35]:<35} | {atraso_txt:<22} | {int(r['Volume_Medio_Garrafoes'])} garrfs/pedido{fuga_txt}")

print(f"\nCSV exportado : {ARQUIVO_CSV}")

# --- HTML ---
COR = {
    "CRITICO":  ("#c0392b", "#fadbd8"),
    "URGENTE":  ("#e67e22", "#fdebd0"),
    "ATENCAO":  ("#d4ac0d", "#fef9e7"),
    "MONITORAR":("#2471a3", "#d6eaf8"),
    "OK":       ("#1e8449", "#d5f5e3"),
}

linhas_html = ""
for _, r in df.iterrows():
    cor_texto, cor_fundo = COR.get(r["Nivel_Alerta"], ("#000", "#fff"))
    atraso_txt = (
        f"<strong>{int(r['Dias_Atraso'])} dias atrasado</strong>"
        if r["Dias_Atraso"] > 0
        else f"em {abs(int(r['Dias_Atraso']))} dias"
        if r["Dias_Atraso"] < 0
        else "hoje"
    )
    fuga_badge = (
        '<span style="background:#c0392b;color:#fff;padding:2px 7px;border-radius:10px;font-size:11px;margin-left:6px">FUGA ALTO</span>'
        if r["Risco_Fuga"] == "Alto" else ""
    )
    garrafoes_risco = f"{int(r['Garrafoes_Risco'])} garrfs em risco" if r["Garrafoes_Risco"] > 0 else "—"
    linhas_html += f"""
    <tr style="background:{cor_fundo}">
      <td style="color:{cor_texto};font-weight:bold;white-space:nowrap">{nivel_para_emoji(r['Nivel_Alerta'])} {r['Nivel_Alerta']}</td>
      <td>{r['Nome_Cliente']}{fuga_badge}</td>
      <td style="text-align:center">{r['Ultima_Compra'].strftime('%d/%m/%Y')}</td>
      <td style="text-align:center">{r['Proxima_Prevista'].strftime('%d/%m/%Y')}</td>
      <td style="text-align:center">{atraso_txt}</td>
      <td style="text-align:center">{int(r['Volume_Medio_Garrafoes'])}</td>
      <td style="text-align:center">{garrafoes_risco}</td>
      <td style="text-align:center">{r['Dia_Favorito']}</td>
    </tr>"""

resumo_html = "".join(
    f'<span style="background:{COR[n][0]};color:#fff;padding:5px 14px;border-radius:14px;margin:4px;display:inline-block;font-weight:bold">'
    f'{nivel_para_emoji(n)} {n}: {contagem.get(n, 0)}</span>'
    for n in ["CRITICO", "URGENTE", "ATENCAO", "MONITORAR", "OK"]
)

html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <title>Alertas Terra Santa — {HOJE.strftime('%d/%m/%Y')}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; background: #f4f6f8; color: #222; }}
    h1 {{ color: #1a5276; }}
    .resumo {{ margin: 16px 0 24px; }}
    table {{ border-collapse: collapse; width: 100%; background: #fff; box-shadow: 0 2px 8px #0001; border-radius: 8px; overflow: hidden; }}
    th {{ background: #1a5276; color: #fff; padding: 10px 12px; text-align: left; font-size: 13px; }}
    td {{ padding: 9px 12px; border-bottom: 1px solid #eee; font-size: 13px; vertical-align: middle; }}
    tr:last-child td {{ border-bottom: none; }}
    .footer {{ margin-top: 16px; color: #888; font-size: 12px; }}
  </style>
</head>
<body>
  <h1>🚨 Sistema de Alertas — Terra Santa</h1>
  <p style="color:#555">Gerado em: <strong>{HOJE.strftime('%d/%m/%Y')}</strong> &nbsp;|&nbsp; Total de clientes: <strong>{len(df)}</strong></p>
  <div class="resumo">{resumo_html}</div>
  <table>
    <thead>
      <tr>
        <th>Nível</th><th>Cliente</th><th>Última Compra</th>
        <th>Próxima Prevista</th><th>Situação</th>
        <th>Vol. Médio (garrfs)</th><th>Garrfs em Risco</th><th>Dia Favorito</th>
      </tr>
    </thead>
    <tbody>{linhas_html}</tbody>
  </table>
  <p class="footer">Terra Santa Automação · Dados: padrao_clientes_avancado.csv</p>
</body>
</html>"""

ARQUIVO_HTML.write_text(html, encoding="utf-8")
print(f"HTML exportado: {ARQUIVO_HTML}")
