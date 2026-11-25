"""
Mesma fórmula de Haversine usada no app (src/lib/geo.ts), reimplementada
aqui só pra podermos calcular e *guardar* a distância da estação junto
com a leitura no banco (o app já calcula isso na hora, pra feedback
imediato na tela de Confirmação — isso aqui é a cópia do lado do
servidor, pra persistir o dado).
"""

import math

from .config import ESTACAO_ATUAL

RAIO_TERRA_M = 6_371_000


def distancia_metros(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    rad1, rad2 = math.radians(lat1), math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(rad1) * math.cos(rad2) * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return RAIO_TERRA_M * c


def avaliar_localizacao(latitude: float | None, longitude: float | None):
    """Retorna (distancia_m, localizacao_ok) comparando com a estação atual."""
    if latitude is None or longitude is None:
        return None, None

    distancia = distancia_metros(
        latitude, longitude, ESTACAO_ATUAL["latitude"], ESTACAO_ATUAL["longitude"]
    )
    ok = distancia <= ESTACAO_ATUAL["raio_tolerancia_m"]
    return distancia, ok
