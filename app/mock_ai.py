"""
"Motor de IA" simulado — fica no lugar do pipeline real de visão
computacional (YOLO11n/YOLO11s/YOLO26n + ensemble WBF + extração de ROIs
+ tratamento geométrico + OCR + interpretação da escala + identificação
da linha d'água, conforme a seção 5 do documento técnico) que ainda não
foi construído neste período.

O formato devolvido aqui já é o contrato de entrada/saída descrito no
documento técnico (seção 5.4) entre a API ("interface de integração") e
o motor de IA. Quando o motor de verdade existir, basta trocar o corpo
de `executar_motor_ia` pela chamada real (YOLO → WBF → OCR → cálculo de
cota), mantendo a mesma assinatura (recebe os bytes da foto, devolve
esse dicionário) — nada mais na API precisa mudar.

Pra parecer uma leitura de régua de verdade (e não um valor aleatório
diferente a cada chamada), os valores são derivados de forma
determinística dos bytes da própria foto — a mesma foto sempre gera o
mesmo resultado, o que ajuda a testar e a demonstrar o fluxo de forma
previsível na apresentação.

TODO (próximos períodos, conforme o documento técnico): substituir o
corpo desta função pelo pipeline real.
"""

import hashlib

SEGMENTO_CM = 100  # tamanho de cada segmento numerado da régua, em cm


def executar_motor_ia(foto_bytes: bytes) -> dict:
    """
    Simula a resposta do motor de IA (seção 5.4 do documento técnico):
    recebe os bytes da foto e devolve o JSON estruturado com a cota
    calculada e os dados intermediários (segmento identificado, contato
    com água, confiança da leitura, etc.) — o mesmo formato que o motor
    de IA real vai devolver no futuro.
    """
    digest = hashlib.sha256(foto_bytes).hexdigest()
    semente = int(digest[:8], 16)

    # faixa plausível de leitura de régua, em cm
    cota_cm = 80 + (semente % 2400) / 10  # 80.0 .. 319.9 cm

    limite_inferior_cm = int(cota_cm // SEGMENTO_CM) * SEGMENTO_CM
    limite_superior_cm = limite_inferior_cm + SEGMENTO_CM
    leitura_segmento_cm = round(cota_cm - limite_inferior_cm)
    cota_calculada_cm = limite_inferior_cm + leitura_segmento_cm

    # perto da borda do segmento, a leitura do número impresso na régua
    # fica ambígua (podia ser o segmento de cima ou o de baixo) — é
    # quando a "IA" teria menos confiança na prática
    distancia_da_borda = min(leitura_segmento_cm, SEGMENTO_CM - leitura_segmento_cm)
    confianca_leitura = "alta" if distancia_da_borda >= 6 else "media"

    # quase sempre a régua está em contato com a água na foto; só numa
    # fatia pequena e determinística dos casos a "IA" não identifica
    # contato (ex.: régua fora d'água, foto de uma situação especial)
    contato_com_agua = "DETECTADO" if semente % 17 != 0 else "NAO_DETECTADO"

    return {
        "status": "AGUARDANDO_CONFIRMACAO",
        "numero_identificador": str(limite_superior_cm),
        "limite_inferior_cm": limite_inferior_cm,
        "limite_superior_cm": limite_superior_cm,
        "leitura_segmento_cm": leitura_segmento_cm,
        "cota_calculada_cm": cota_calculada_cm,
        "cota_calculada_m": round(cota_calculada_cm / 100, 2),
        "contato_com_agua": contato_com_agua,
        "confianca_leitura": confianca_leitura,
        # o app sempre pede confirmação do observador antes de salvar a
        # leitura definitiva (é o fluxo Captura → Processando →
        # Confirmação inteiro), então esse campo é sempre verdadeiro
        # aqui — o "humano no circuito" já é parte do produto, não só
        # uma reação a baixa confiança.
        "requer_confirmacao_humana": True,
    }
