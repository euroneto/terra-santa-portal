# Guia de Deploy — Terra Santa Portal no Streamlit Cloud

## O que vamos fazer
Publicar o portal em `https://terrasanta.streamlit.app` (ou nome similar),
acessível 24h/dia por qualquer pessoa com o link e a senha.

---

## PARTE 1 — Google Sheets (base de dados persistente)

### 1.1 Criar a Google Sheet

1. Aceda a **sheets.google.com**
2. Clique em **+ Nova planilha**
3. Nomeie-a: `Terra Santa · Cérebro`
4. Crie duas abas (separadores na parte inferior):
   - Renomeie "Página1" para: **`cerebro`**
   - Clique no **+** e nomeie a nova aba: **`vendas_raw`**
5. **Copie o ID da URL** — é a parte entre `/d/` e `/edit`:
   ```
   https://docs.google.com/spreadsheets/d/ESTE_É_O_ID/edit
   ```

### 1.2 Criar a Conta de Serviço Google (chave de acesso)

1. Aceda a **console.cloud.google.com**
2. Clique em **"Select a project"** → **"New Project"**
   - Nome: `terra-santa-portal` → **Create**
3. No menu lateral: **APIs & Services → Library**
   - Pesquise **"Google Sheets API"** → Enable
   - Pesquise **"Google Drive API"** → Enable
4. No menu lateral: **APIs & Services → Credentials**
   - Clique **"+ Create Credentials" → "Service account"**
   - Nome: `terra-santa` → **Done**
5. Clique na conta de serviço criada → separador **"Keys"**
   - **Add Key → Create new key → JSON → Create**
   - Um ficheiro `.json` vai ser descarregado (guarde-o bem!)

### 1.3 Dar acesso da Sheet à conta de serviço

1. Abra o ficheiro `.json` descarregado
2. Copie o valor do campo `"client_email"` (ex: `terra-santa@terra-santa-portal.iam.gserviceaccount.com`)
3. Na Google Sheet, clique em **Partilhar (Share)**
4. Cole o `client_email` no campo de email → **Editor** → **Enviar**

---

## PARTE 2 — GitHub (repositório do código)

### 2.1 Criar o repositório

1. Aceda a **github.com** → clique em **"New repository"**
2. Nome: `terra-santa-portal`
3. Visibilidade: **Private** (privado)
4. Clique **"Create repository"**

### 2.2 Fazer upload dos ficheiros

Na página do repositório recém-criado:
1. Clique em **"uploading an existing file"**
2. Arraste TODOS os ficheiros da pasta `terra-santa-automacao`, **EXCEPTO**:
   - `.streamlit/secrets.toml` ← **NUNCA enviar** (já está no .gitignore)
   - `_vendas_acumuladas.csv`
3. Clique **"Commit changes"**

> ✅ O `.gitignore` já está configurado para bloquear o `secrets.toml`.

---

## PARTE 3 — Streamlit Community Cloud

### 3.1 Criar conta e ligar ao GitHub

1. Aceda a **share.streamlit.io**
2. Clique **"Sign up"** → **"Continue with GitHub"**
3. Autorize o acesso ao GitHub

### 3.2 Deploy da app

1. Clique **"New app"**
2. Seleccione o repositório: `terra-santa-portal`
3. Branch: `main`
4. Main file path: `portal_admin.py`
5. Clique **"Advanced settings"** (IMPORTANTE — ver próximo passo)

### 3.3 Configurar os Secrets (credenciais seguras)

No campo **"Secrets"** do painel de deploy, cole EXACTAMENTE isto
(substituindo os valores do ficheiro `.json` descarregado e o ID da sua Sheet):

```toml
[pontti_erp]
url_base = "https://ponttierp.com/terrasanta/"
login    = "Euro Neto"
senha    = "123"

[google_sheets]
spreadsheet_id    = "COLE_AQUI_O_ID_DA_SUA_SHEET"
worksheet_cerebro = "cerebro"
worksheet_vendas  = "vendas_raw"

[gcp_service_account]
type                        = "service_account"
project_id                  = "COLE_DO_JSON"
private_key_id              = "COLE_DO_JSON"
private_key                 = "COLE_DO_JSON (a linha longa com -----BEGIN...)"
client_email                = "COLE_DO_JSON"
client_id                   = "COLE_DO_JSON"
auth_uri                    = "https://accounts.google.com/o/oauth2/auth"
token_uri                   = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url        = "COLE_DO_JSON"
```

4. Clique **"Deploy!"**
5. Aguarde ~2 minutos — o link ficará disponível.

---

## PARTE 4 — Primeira carga de dados

Após o deploy:
1. Aceda ao link gerado (ex: `https://terrasanta.streamlit.app`)
2. Faça login com a senha `TerraSanta2026`
3. Vá a **🔗 Sincronização ERP → Injectar Dados de Teste**
4. Faça upload do ficheiro `Vendas Terra Santa 2026 - 07042026065651_planilha.csv`
5. O cérebro será calculado e guardado automaticamente no Google Sheets

A partir daqui, os dados persistem para sempre — mesmo que a app reinicie.

---

## PARTE 5 — Partilhar com a Nathalya

1. Copie o link da app (ex: `https://terrasanta.streamlit.app`)
2. Envie à Nathalya
3. Ela abre no browser → insere a senha → acede ao portal completo

**Sem instalação, sem configuração, funciona em qualquer dispositivo.**

---

## Resumo das credenciais a guardar

| O quê | Onde guardar |
|---|---|
| Ficheiro `.json` da conta de serviço | OneDrive / pasta segura local |
| ID da Google Sheet | Secrets do Streamlit Cloud |
| Senha do portal (`TerraSanta2026`) | Partilhar apenas com quem deve aceder |
| Link da app Streamlit | Partilhar livremente |
