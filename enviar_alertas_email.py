"""
Envio Automático de Alertas por E-mail — Terra Santa
Lê alertas_clientes.csv, filtra nível CRITICO e envia e-mail HTML via Gmail.

Configuração necessária (arquivo .env):
  GMAIL_EMAIL=seu_email@gmail.com
  GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx

Como gerar Senha de App:
  1. Acesse myaccount.google.com
  2. Segurança > Verificação em duas etapas (ative se não tiver)
  3. Segurança > Senhas de app > Selecione "Outro" > Digite "Terra Santa"
  4. Copie a senha gerada e cole no .env acima
"""

import smtplib
import pandas as pd
from pathlib import Path
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv
import os
import sys

# --- Configuração ---
BASE_DIR       = Path(__file__).parent
ARQUIVO_CSV    = BASE_DIR / "alertas_clientes.csv"
ARQUIVO_HTML   = BASE_DIR / "alertas_clientes.html"
HOJE           = date.today().strftime("%d/%m/%Y")

load_dotenv(BASE_DIR / ".env")
GMAIL_EMAIL    = os.getenv("GMAIL_EMAIL", "")
GMAIL_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

# Validação das credenciais
if not GMAIL_EMAIL or GMAIL_EMAIL == "seu_email@gmail.com":
    print("[ERRO] Configure o GMAIL_EMAIL no arquivo .env")
    sys.exit(1)
if not GMAIL_PASSWORD or GMAIL_PASSWORD == "xxxx xxxx xxxx xxxx":
    print("[ERRO] Configure o GMAIL_APP_PASSWORD no arquivo .env")
    sys.exit(1)

# --- Leitura dos alertas ---
if not ARQUIVO_CSV.exists():
    print("[ERRO] alertas_clientes.csv nao encontrado. Execute alertas_clientes.py primeiro.")
    sys.exit(1)

df = pd.read_csv(ARQUIVO_CSV)
criticos = df[df["Nivel_Alerta"] == "CRITICO"].copy()
urgentes = df[df["Nivel_Alerta"] == "URGENTE"].copy()

if criticos.empty:
    print("[OK] Nenhum cliente CRITICO hoje. E-mail nao enviado.")
    sys.exit(0)

# --- Construção do e-mail HTML ---
def linha_tabela(row, cor_fundo, cor_texto):
    atraso = int(row["Dias_Atraso"])
    atraso_txt = f"{atraso} dias atrasado" if atraso > 0 else ("hoje" if atraso == 0 else f"em {abs(atraso)} dias")
    fuga_badge = (
        '<span style="background:#c0392b;color:#fff;padding:2px 6px;border-radius:8px;font-size:11px;margin-left:5px">FUGA ALTO</span>'
        if row["Risco_Fuga"] == "Alto" else ""
    )
    garrfs_risco = f"{int(row['Garrafoes_Risco'])} garrfs em risco" if row["Garrafoes_Risco"] > 0 else "—"
    return f"""
    <tr style="background:{cor_fundo}">
      <td style="padding:9px 12px;border-bottom:1px solid #eee;color:{cor_texto};font-weight:bold">{row['Nivel_Alerta']}</td>
      <td style="padding:9px 12px;border-bottom:1px solid #eee">{row['Nome_Cliente']}{fuga_badge}</td>
      <td style="padding:9px 12px;border-bottom:1px solid #eee;text-align:center">{row.get('Ultima_Compra','—')}</td>
      <td style="padding:9px 12px;border-bottom:1px solid #eee;text-align:center">{atraso_txt}</td>
      <td style="padding:9px 12px;border-bottom:1px solid #eee;text-align:center">{int(row['Volume_Medio_Garrafoes'])}</td>
      <td style="padding:9px 12px;border-bottom:1px solid #eee;text-align:center">{garrfs_risco}</td>
    </tr>"""

linhas_criticos = "".join(linha_tabela(r, "#fadbd8", "#c0392b") for _, r in criticos.iterrows())
linhas_urgentes = "".join(linha_tabela(r, "#fdebd0", "#e67e22") for _, r in urgentes.head(10).iterrows())

urgentes_extra = ""
if len(urgentes) > 10:
    urgentes_extra = f'<p style="color:#888;font-size:12px">... e mais {len(urgentes)-10} clientes urgentes no ficheiro CSV.</p>'

cabecalho_tabela = """
<tr style="background:#1a5276;color:#fff">
  <th style="padding:9px 12px;text-align:left">Nível</th>
  <th style="padding:9px 12px;text-align:left">Cliente</th>
  <th style="padding:9px 12px;text-align:center">Última Compra</th>
  <th style="padding:9px 12px;text-align:center">Situação</th>
  <th style="padding:9px 12px;text-align:center">Vol. Médio</th>
  <th style="padding:9px 12px;text-align:center">Garrfs em Risco</th>
</tr>"""

html_body = f"""
<html><body style="font-family:Arial,sans-serif;background:#f4f6f8;padding:24px">
<div style="max-width:860px;margin:0 auto;background:#fff;border-radius:10px;padding:28px;box-shadow:0 2px 10px #0002">
  <h2 style="color:#c0392b;margin-top:0">🚨 Alerta Terra Santa — {HOJE}</h2>
  <p style="color:#555">Existem <strong>{len(criticos)} clientes em nível CRÍTICO</strong> e <strong>{len(urgentes)} em URGENTE</strong> que precisam de atenção imediata.</p>

  <h3 style="color:#c0392b;border-left:4px solid #c0392b;padding-left:10px">🔴 CRÍTICO ({len(criticos)} clientes)</h3>
  <table style="border-collapse:collapse;width:100%">
    {cabecalho_tabela}{linhas_criticos}
  </table>

  <h3 style="color:#e67e22;border-left:4px solid #e67e22;padding-left:10px;margin-top:24px">🟠 URGENTE ({len(urgentes)} clientes)</h3>
  <table style="border-collapse:collapse;width:100%">
    {cabecalho_tabela}{linhas_urgentes}
  </table>
  {urgentes_extra}

  <hr style="border:none;border-top:1px solid #eee;margin:24px 0">
  <p style="color:#aaa;font-size:11px">Terra Santa Automação · Gerado automaticamente por enviar_alertas_email.py</p>
</div>
</body></html>"""

# --- Envio via Gmail SMTP ---
msg = MIMEMultipart("alternative")
msg["Subject"] = f"[Terra Santa] {len(criticos)} Clientes CRITICOS em {HOJE}"
msg["From"]    = GMAIL_EMAIL
msg["To"]      = GMAIL_EMAIL
msg.attach(MIMEText(html_body, "html", "utf-8"))

print(f"Conectando ao Gmail ({GMAIL_EMAIL})...")
try:
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(GMAIL_EMAIL, GMAIL_PASSWORD)
        smtp.sendmail(GMAIL_EMAIL, GMAIL_EMAIL, msg.as_string())
    print(f"[OK] E-mail enviado com sucesso para {GMAIL_EMAIL}")
    print(f"     Criticos: {len(criticos)} | Urgentes: {len(urgentes)}")
except smtplib.SMTPAuthenticationError:
    print("[ERRO] Autenticacao falhou. Verifique se usou uma Senha de App (nao a senha normal).")
    print("       Gere em: myaccount.google.com > Seguranca > Senhas de app")
    sys.exit(1)
except smtplib.SMTPException as e:
    print(f"[ERRO] Falha SMTP: {e}")
    sys.exit(1)
except Exception as e:
    print(f"[ERRO] {e}")
    sys.exit(1)
