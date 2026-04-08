import pandas as pd
import numpy as np
from pathlib import Path

# --- Configuração ---
ARQUIVO_CSV = Path(r"C:\Users\euron\Downloads\Vendas Terra Santa 2026 - 07042026065651_planilha.csv")
ARQUIVO_SAIDA = Path(r"C:\Users\euron\Downloads\terra-santa-automacao\padrao_clientes_avancado.csv")
MIN_COMPRAS = 3  # mínimo de compras para análise
LIMIAR_FUGA = 1.30  # 30% acima da média histórica

DIAS_SEMANA = {
    0: "Segunda-feira",
    1: "Terça-feira",
    2: "Quarta-feira",
    3: "Quinta-feira",
    4: "Sexta-feira",
    5: "Sábado",
    6: "Domingo",
}

# --- Leitura e limpeza ---
print("Carregando dados...")
df = pd.read_csv(ARQUIVO_CSV, skiprows=10, header=0)
df.columns = [
    "Lanc", "Data", "Cliente", "Valor_Unit",
    "Qtd_Confirmados", "Qtd_Faturado", "Creditos",
    "Qtd_Envasado", "Total", "Valor_Recebido", "NF"
]

# Limpar linhas sem data ou cliente
df = df.dropna(subset=["Data", "Cliente"])
df = df[df["Data"].str.match(r"\d{2}/\d{2}/\d{4}", na=False)]

# Converter tipos
df["Data"] = pd.to_datetime(df["Data"], format="%d/%m/%Y")
df["Qtd_Confirmados"] = pd.to_numeric(
    df["Qtd_Confirmados"].astype(str).str.replace(",", "."), errors="coerce"
)

# Extrair código e nome do cliente (formato "0211 : NOME")
df["Cod_Cliente"] = df["Cliente"].str.extract(r"^(\d+)")
df["Nome_Cliente"] = df["Cliente"].str.extract(r"^\d+\s*:\s*(.+)$")

print(f"Total de registros válidos: {len(df)}")
print(f"Clientes únicos: {df['Cod_Cliente'].nunique()}")

# --- Análise por cliente ---
resultados = []

for cod, grupo in df.groupby("Cod_Cliente"):
    grupo = grupo.sort_values("Data")
    n_compras = len(grupo)

    if n_compras <= MIN_COMPRAS:
        continue

    nome = grupo["Nome_Cliente"].iloc[-1]

    # 1. Ciclo Médio de Dias (intervalo entre compras consecutivas)
    datas = grupo["Data"].values
    intervalos = np.diff(datas).astype("timedelta64[D]").astype(int)
    ciclo_medio = round(float(np.mean(intervalos)), 1)

    # 2. Volume Médio por Pedido
    volume_medio = round(grupo["Qtd_Confirmados"].mean(), 1)

    # 3. Dia da Semana Favorito
    dia_counts = grupo["Data"].dt.dayofweek.value_counts()
    dia_favorito = DIAS_SEMANA[dia_counts.idxmax()]

    # 4. Alerta de Tendência de Fuga
    # Média dos últimos 3 intervalos (últimas 4 compras)
    if len(intervalos) >= 3:
        media_recente = float(np.mean(intervalos[-3:]))
    else:
        media_recente = float(np.mean(intervalos))

    if ciclo_medio > 0 and media_recente >= ciclo_medio * LIMIAR_FUGA:
        risco_fuga = "Alto"
    else:
        risco_fuga = "Baixo"

    # Data da última compra e próxima prevista
    ultima_compra = grupo["Data"].max()
    proxima_prevista = ultima_compra + pd.Timedelta(days=int(ciclo_medio))

    resultados.append({
        "Cod_Cliente": cod,
        "Nome_Cliente": nome,
        "Total_Compras": n_compras,
        "Ciclo_Medio_Dias": ciclo_medio,
        "Media_Recente_Dias": round(media_recente, 1),
        "Volume_Medio_Garrafoes": volume_medio,
        "Dia_Favorito": dia_favorito,
        "Ultima_Compra": ultima_compra.strftime("%d/%m/%Y"),
        "Proxima_Prevista": proxima_prevista.strftime("%d/%m/%Y"),
        "Risco_Fuga": risco_fuga,
    })

# --- Exportar ---
resultado_df = pd.DataFrame(resultados)
resultado_df = resultado_df.sort_values("Risco_Fuga", ascending=False)  # Alto primeiro

resultado_df.to_csv(ARQUIVO_SAIDA, index=False, encoding="utf-8-sig")

# --- Relatório resumido no terminal ---
total = len(resultado_df)
alto_risco = (resultado_df["Risco_Fuga"] == "Alto").sum()
baixo_risco = (resultado_df["Risco_Fuga"] == "Baixo").sum()

print("\n" + "=" * 55)
print("        CEREBRO AVANCADO — RESULTADO FINAL")
print("=" * 55)
print(f"  Clientes analisados (> {MIN_COMPRAS} compras): {total}")
print(f"  Risco de Fuga ALTO  : {alto_risco} clientes ({alto_risco/total*100:.1f}%)")
print(f"  Risco de Fuga BAIXO : {baixo_risco} clientes ({baixo_risco/total*100:.1f}%)")
print("=" * 55)

print("\n--- TOP 10 clientes com MAIOR risco de fuga ---")
colunas_exibir = ["Nome_Cliente", "Ciclo_Medio_Dias", "Media_Recente_Dias", "Volume_Medio_Garrafoes", "Dia_Favorito", "Proxima_Prevista"]
top_alto = resultado_df[resultado_df["Risco_Fuga"] == "Alto"].head(10)
if not top_alto.empty:
    print(top_alto[colunas_exibir].to_string(index=False))
else:
    print("  Nenhum cliente com risco alto identificado.")

print(f"\nFicheiro exportado: {ARQUIVO_SAIDA}")
