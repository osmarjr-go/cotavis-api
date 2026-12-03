# Como pegar as fotos reais do CotaVis pra testar o pipeline

O app já está mandando as fotos de verdade pra API na nuvem (Render) — não
precisa de nada ligado no notebook do Osmar. Pra testar o pipeline
YOLO/OCR em fotos reais tiradas pelo app, é só baixar essas fotos daqui:

- Endereço da API: `https://cotavis-api.onrender.com`
- Não precisa de senha/chave — os endpoints de leitura são abertos.

## 1. Ver quais leituras existem

Abre no navegador:
`https://cotavis-api.onrender.com/leituras`

Isso devolve uma lista em JSON, uma entrada por foto enviada pelo app, com
um campo `"id"` em cada uma (é esse id que identifica a foto).

Também dá pra explorar isso de um jeito mais visual pelo Swagger:
`https://cotavis-api.onrender.com/docs` → procura `GET /leituras` → "Try it
out" → "Execute".

## 2. Baixar a foto de uma leitura específica

Pega um dos ids do passo 1 e abre (ou baixa):
`https://cotavis-api.onrender.com/leituras/<id>/foto`

Isso devolve a foto original, do jeito que o app mandou.

## 3. Baixar todas de uma vez (script pronto)

Pra não ter que fazer isso uma por uma, salva o script abaixo como
`baixar_fotos_cotavis.py` e roda com qualquer Python (não precisa dos
ambientes do YOLO/Paddle pra isso, é só biblioteca padrão):

```python
"""Baixa todas as fotos já enviadas pelo app CotaVis pra API no Render,
pra servirem de teste real pro pipeline YOLO/OCR."""
import json
import urllib.request
from pathlib import Path

BASE = "https://cotavis-api.onrender.com"
PASTA_SAIDA = Path("fotos_cotavis")
PASTA_SAIDA.mkdir(exist_ok=True)

with urllib.request.urlopen(f"{BASE}/leituras?limit=200") as resp:
    leituras = json.loads(resp.read())

print(f"{len(leituras)} leitura(s) encontrada(s) na API.")

for leitura in leituras:
    id_leitura = leitura["id"]
    destino = PASTA_SAIDA / f"leitura_{id_leitura}.jpg"
    url_foto = f"{BASE}/leituras/{id_leitura}/foto"
    try:
        urllib.request.urlretrieve(url_foto, destino)
        print(f"  ok: leitura {id_leitura} -> {destino}")
    except Exception as e:
        print(f"  falhou: leitura {id_leitura} ({e})")

print("Pronto. Fotos salvas em:", PASTA_SAIDA.resolve())
```

Rodando:
```powershell
python baixar_fotos_cotavis.py
```

As fotos caem numa pasta `fotos_cotavis\` do lado do script, já nomeadas
pelo id da leitura (`leitura_7.jpg`, etc.). É só apontar o `pipeline.py`
pra qualquer uma delas, igual já fizemos aqui:

```powershell
.\.venv_paddleocr\Scripts\python.exe pipeline.py "fotos_cotavis\leitura_7.jpg" --python-yolo .\.venv\Scripts\python.exe --python-ocr .\.venv_paddleocr\Scripts\python.exe --device auto --timeout 7200
```

## Importante — o que ainda NÃO dá pra fazer

Isso aqui só cobre buscar as fotos pra testar. Ainda não existe um jeito
de o pipeline devolver o resultado da análise de volta pra dentro da API
— hoje o pipeline real só gera candidatos (nunca uma cota final), e isso é
diferente do formato que a API já espera. Essa parte (como plugar o
resultado do pipeline de volta no app) é um passo que o Osmar e o resto do
grupo ainda precisam decidir juntos antes de ligar os dois de verdade.
