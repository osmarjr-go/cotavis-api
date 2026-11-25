# CotaVis API (modo mock)

API em FastAPI que o app CotaVis usa pra salvar as leituras, confirmar a
cota, listar o histórico e reportar problemas. É "modo mock" porque a
estimativa de cota ainda não vem do pipeline de visão computacional
(isso é trabalho de próximos períodos) — ela vem de `app/mock_ai.py`,
uma função determinística que simula a IA. Todo o resto (banco de
dados, endpoints, contrato com o app, armazenamento da foto) já é real.

## Dia da apresentação: rodando na nuvem (sem precisar do notebook)

Pra não depender do notebook ligado, cabo USB, ou Wi-Fi/hotspot da sala,
a forma recomendada é hospedar esta API gratuitamente no
[Render](https://render.com) — ela fica no ar 24h num endereço fixo, e o
tablet só precisa de internet (Wi-Fi ou dados móveis) normal, de
qualquer lugar.

As fotos ficam guardadas dentro do próprio banco de dados (não em
arquivo no disco do servidor), porque servidores "na nuvem" como esse
geralmente *não* têm disco permanente entre reinícios — guardar no banco
evita esse problema completamente.

### Passo 1 — Colocar o código num repositório do GitHub

Se você ainda não tem conta no GitHub, crie uma gratuita em
https://github.com/signup. Depois, crie um repositório novo e vazio
(botão "New repository"), por exemplo chamado `cotavis-api` — pode ser
público ou privado.

No PowerShell, dentro da pasta `cotavis-api` (`cd C:\Projetos\cotavis-api`):

```
git init
git add .
git commit -m "API do CotaVis"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/cotavis-api.git
git push -u origin main
```

Troque `SEU_USUARIO` pelo seu usuário do GitHub. No `git push`, o
Windows vai abrir uma janela pra você fazer login no GitHub (ou pedir
usuário/token) — é só seguir a tela.

### Passo 2 — Criar conta no Render e fazer o deploy

1. Crie uma conta gratuita em https://dashboard.render.com/register —
   mais fácil ainda se você escolher "Sign up with GitHub" (já conecta
   as duas contas de uma vez).
2. No dashboard do Render, clique em **New +** → **Blueprint**.
3. Selecione o repositório `cotavis-api` que você acabou de criar. O
   Render vai detectar o arquivo `render.yaml` que já está neste
   projeto — ele descreve tanto a API quanto o banco Postgres
   automaticamente.
4. Clique em **Apply** (ou **Create New Resources**). O Render vai criar
   os dois serviços (API + banco) e já conectar um no outro sozinho
   (variável `DATABASE_URL`). Leva de 2 a 5 minutos pra ficar pronto —
   acompanhe pelo log na tela.
5. Quando o deploy terminar, clique no serviço `cotavis-api` e copie a
   URL dele no topo da página (algo como
   `https://cotavis-api-xxxx.onrender.com`).
6. Teste no seu navegador: abra `https://SUA-URL.onrender.com/health` —
   deve aparecer `{"status":"ok","estacao":"Rio Meia Ponte — Goiânia"}`.
   Também dá pra ver todos os endpoints em
   `https://SUA-URL.onrender.com/docs`.

### Passo 3 — Apontar o app pra essa API

No projeto `cotavis-app`, edite (ou crie) o arquivo `.env` na raiz:

```
EXPO_PUBLIC_API_BASE_URL=https://SUA-URL.onrender.com
```

Depois disso, gere um **novo build** do app (`npx eas-cli@latest build
--platform android --profile preview`, ou o profile que você estiver
usando) — como não há atualização "OTA" nesse tipo de build, qualquer
mudança no `.env` só chega no app instalado através de um build novo.
Instale o APK novo no tablet e pronto: não precisa mais de cabo USB,
`adb reverse`, nem do notebook ligado durante a apresentação.

### Duas coisas do plano gratuito pra saber

- **A API "dorme" depois de 15 minutos sem uso**, e demora cerca de 1
  minuto pra "acordar" na primeira requisição seguinte (pode parecer
  que travou — não travou). **Antes de começar a apresentação**, abra
  `https://SUA-URL.onrender.com/health` no navegador do celular/tablet
  um ou dois minutos antes, só pra "acordar" o servidor com
  antecedência.
- **O banco Postgres gratuito expira 30 dias após ser criado** (depois
  disso, some, a menos que você faça upgrade). Como a apresentação é
  daqui a pouco tempo, isso não deve ser problema — só não vale criar o
  banco com muita antecedência demais nem esperar usá-lo por meses sem
  recriar.

## Rodando no seu PC (desenvolvimento/testes antes do dia)

### 1. Instalar as dependências (uma vez só)

Abra o PowerShell ou o Prompt de Comando nesta pasta (`cotavis-api`) e
rode:

```
pip install -r requirements.txt
```

Isso já basta — **não precisa instalar PostgreSQL**. Por padrão a API
usa SQLite, que é só um arquivo (`cotavis.db`) criado automaticamente
na primeira vez que você rodar.

### 2. Cabo USB + `adb reverse` (só pra testes locais, sem precisar de Wi-Fi)

Se quiser testar antes do dia da apresentação sem usar a API na nuvem,
ligue o tablet no notebook por cabo USB. Com a depuração USB ativada no
tablet, rode no PC:

```
adb reverse tcp:8000 tcp:8000
```

Isso faz o app (que, por padrão, tenta falar com `http://localhost:8000`
quando não há `EXPO_PUBLIC_API_BASE_URL` configurada) encontrar a API
rodando no seu PC através do cabo, sem precisar descobrir IP.

### 3. Iniciar a API

```
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Deixe essa janela aberta — é o servidor rodando. Pra testar que
funcionou, abra no navegador do próprio PC:

```
http://localhost:8000/health
```

Deve aparecer `{"status":"ok","estacao":"Rio Meia Ponte — Goiânia"}`.
Também dá pra ver a documentação interativa de todos os endpoints em
`http://localhost:8000/docs`.

## Usando PostgreSQL manualmente (opcional, só pra testes locais)

Se preferir usar PostgreSQL em vez do SQLite padrão durante os testes
no seu PC:

1. Instale o PostgreSQL no seu PC e crie um banco (ex.: `cotavis_db`)
   e um usuário com permissão nele.
2. Antes de iniciar a API, defina a variável de ambiente
   `DATABASE_URL`, por exemplo no PowerShell:

   ```
   $env:DATABASE_URL = "postgresql+psycopg2://usuario:senha@localhost:5432/cotavis_db"
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

Nenhum outro arquivo do projeto muda — o SQLAlchemy cuida da
diferença entre os dois bancos. No Render (produção), isso já é feito
automaticamente pelo `render.yaml`.

## Estrutura

- `app/main.py` — os endpoints (rotas da API).
- `app/models.py` — as tabelas do banco (`Leitura`, `Problema`).
- `app/schemas.py` — formato dos dados que entram/saem da API.
- `app/mock_ai.py` — a "IA" simulada (cota sugerida + confiança).
- `app/geo.py` — mesma fórmula de distância (Haversine) usada no app,
  calculada de novo aqui pra guardar junto com a leitura no banco.
- `app/config.py` — configuração (banco de dados, estação cadastrada).
- `render.yaml` — descreve pro Render como criar a API + o banco
  Postgres gratuitos de uma vez só (usado no Passo 2 acima).

As fotos enviadas pelo app ficam guardadas dentro do banco de dados
(coluna binária da tabela `leituras`), não em arquivos — por isso não
existe mais uma pasta `storage/fotos/`.

## Endpoints

| Método | Rota                          | Pra quê                                   |
|--------|-------------------------------|--------------------------------------------|
| POST   | `/leituras`                   | Envia foto + GPS, recebe a cota sugerida   |
| POST   | `/leituras/{id}/confirmar`    | Confirma a leitura (normal/ondulação/especial) |
| GET    | `/leituras`                   | Lista as leituras (tela Histórico)         |
| GET    | `/leituras/{id}`              | Detalhe de uma leitura (tela Detalhe)      |
| GET    | `/leituras/{id}/foto`         | Devolve a foto da leitura (bytes da imagem) |
| POST   | `/problemas`                  | Reporta um problema (tela Reportar problema) |
| GET    | `/health`                     | Checagem rápida de conexão                 |
