"""
Configuração da API do CotaVis.

Por padrão usa SQLite (arquivo local `cotavis.db`, zero configuração) — boa
pra rodar no seu PC durante o desenvolvimento/testes.

Quando a API está hospedada na nuvem (ex.: Render, veja o README.md),
quem define DATABASE_URL é a própria plataforma, apontando pro banco
Postgres gerenciado — não precisa configurar nada manualmente nesse caso.

Se quiser (ou precisar) usar PostgreSQL manualmente, defina a variável de
ambiente DATABASE_URL antes de iniciar, por exemplo:

    set DATABASE_URL=postgresql+psycopg2://cotavis:cotavis123@localhost:5432/cotavis_db

O resto do código (models, endpoints) não muda nada — é só troca de
"motor" por baixo do SQLAlchemy. As fotos ficam salvas dentro do próprio
banco (não em disco), então isso também funciona sem alterações num
servidor cujo disco não é permanente entre deploys.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    f"sqlite:///{BASE_DIR / 'cotavis.db'}",
)

# Plataformas como o Render entregam a URL do Postgres sem indicar o
# driver (ex.: "postgresql://..."). Sem isso, versões recentes do
# SQLAlchemy tentam usar o driver "psycopg" (v3), que não instalamos —
# instalamos "psycopg2-binary" (requirements.txt). Forçar o driver aqui
# evita esse erro, não importa como a plataforma formata a string.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

# Mesma estação cadastrada em src/constants/station.ts do app, pra manter
# os dois lados (API e app) de acordo enquanto só existe uma estação.
ESTACAO_ATUAL = {
    "nome": "Rio Meia Ponte — Goiânia",
    "codigo": "RMP-04",
    "latitude": -16.6799,
    "longitude": -49.2550,
    "raio_tolerancia_m": 50,
}

# Tempo (segundos) que o endpoint de criação de leitura espera antes de
# devolver a resposta — simula o processamento da imagem (etapa que, na
# versão final, será o pipeline real em Python/OpenCV). Mantém a tela de
# "Processando" do app com sentido visual mesmo em modo mock.
TEMPO_PROCESSAMENTO_MOCK_S = 1.4
