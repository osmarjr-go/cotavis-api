# Guia da apresentação — CotaVis (PI-1)

Este guia cobre três coisas que a demonstração ao vivo precisa mostrar:
funcionar 100% sem depender do seu notebook, continuar funcionando sem
internet (e sincronizar sozinho depois), e provar — ao vivo — que a foto
foi salva num banco de dados de verdade e que a "IA" já fala o formato
exato do documento técnico (seção 5.4).

## 0. Antes do dia (fazer com calma, não na hora)

1. **Backend**: subir as mudanças pro GitHub (isso redeploya o Render sozinho):
   ```
   cd C:\Projetos\cotavis-api
   git add .
   git commit -m "Adiciona endpoint de prova do Motor de IA e fila offline no app"
   git push
   ```
   Espere o Render mostrar "Deployed" em `cotavis-api` (dashboard do Render).

2. **App**: instalar a biblioteca da fila offline e gerar um novo APK:
   ```
   cd C:\Projetos\cotavis-app
   npx expo install @react-native-async-storage/async-storage
   npx eas-cli@latest build --platform android --profile preview
   ```
   Quando terminar, instale o novo APK no tablet (QR code do terminal, igual das
   outras vezes).

3. **(Opcional, só se quiser a prova do banco via linha de comando)** Instale o
   cliente `psql` no seu notebook. No PowerShell, como administrador:
   ```
   winget install PostgreSQL.PostgreSQL
   ```
   Teste digitando `psql --version` depois de instalar (pode precisar abrir um
   PowerShell novo). Isso é opcional — a seção 2 abaixo já tem um jeito de
   provar sem precisar instalar nada.

## 1. Demonstração: funciona sem internet

1. No tablet, ative o **modo avião**.
2. Abra o CotaVis → **Capturar foto** → tire a foto da régua normalmente.
3. A tela de Processando tenta falar com a API, não consegue (sem internet) e
   segue sozinha pra Confirmação já **em modo offline** — aparece um aviso
   amarelo "Sem internet — a leitura fica guardada no aparelho...".
4. Preencha a cota manualmente (como um observador real faria lendo a régua) e
   toque em **Guardar leitura — pendente**.
5. Volte pra **Início**: o card "Pendentes de sincronização" mostra essa
   leitura, com a foto e o badge amarelo "Pendente". Isso prova que nada foi
   perdido mesmo sem internet.
6. Desative o modo avião. Em até ~20 segundos (sem precisar fazer nada), o
   app sincroniza sozinho: o card de pendentes esvazia, e a leitura aparece no
   **Histórico** como sincronizada/confirmada.

## 2. Demonstração: prova de que a foto foi salva no banco

**Caminho mais simples (sem instalar nada):** abra o navegador do notebook em
`https://cotavis-api.onrender.com/docs` (a documentação interativa da API —
Swagger). Ache o endpoint **GET /leituras** e clique em "Try it out" → "Execute"
pra listar as leituras reais já gravadas no banco (mostra o `id` de cada uma).
Pegue um `id` e abra diretamente no navegador:
`https://cotavis-api.onrender.com/leituras/<id>/foto` — a foto abre na tela,
vinda direto do banco de dados (ela não existe em nenhum arquivo do servidor,
só dentro da tabela `leituras`, coluna binária `foto_dado`).

**Caminho com mais impacto (se instalou o `psql` no passo 0.3):** no painel do
Render, abra o banco `cotavis-db` → aba **Connect** → copie o **PSQL Command**
(ou a "External Database URL"). No PowerShell:
```
psql "<cole aqui o comando/URL copiado do Render>"
```
Dentro do `psql`, rode a consulta SQL (mostra o `id`, a estação, o tamanho em
bytes da foto gravada e a data — sem despejar os bytes binários no terminal):
```sql
SELECT id, estacao_nome, octet_length(foto_dado) AS tamanho_foto_bytes, criado_em
FROM leituras
ORDER BY criado_em DESC
LIMIT 5;
```
Ver uma coluna `tamanho_foto_bytes` com um número (ex.: 180000+) prova, na raiz
do banco de dados — sem passar pelo código do app — que a foto está realmente
armazenada ali dentro.

## 3. Demonstração: o Motor de IA já fala o formato do documento (seção 5.4)

No mesmo `https://cotavis-api.onrender.com/docs`, ache o endpoint **GET
/leituras/{leitura_id}/motor-ia** → "Try it out" → informe o `id` de uma
leitura existente → "Execute". A resposta vem exatamente no formato da seção
5.4 do documento técnico:

```json
{
  "status": "AGUARDANDO_CONFIRMACAO",
  "numero_identificador": "200",
  "limite_inferior_cm": 100,
  "limite_superior_cm": 200,
  "leitura_segmento_cm": 42,
  "cota_calculada_cm": 142,
  "cota_calculada_m": 1.42,
  "contato_com_agua": "DETECTADO",
  "confianca_leitura": "alta",
  "requer_confirmacao_humana": true
}
```

Hoje esses valores vêm do mock determinístico (`app/mock_ai.py` — mesmo
hash da foto sempre dá o mesmo resultado, pra ser reproduzível numa
demonstração). No próximo período, é só trocar o conteúdo dessa função pelo
pipeline real (YOLO11n/YOLO11s/YOLO26n + ensemble WBF + OCR) — o contrato
(o formato do JSON, os nomes dos campos) já é exatamente este, então nada
mais no app ou na API precisa mudar.
