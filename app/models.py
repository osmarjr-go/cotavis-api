from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class Leitura(Base):
    """
    Uma leitura de régua enviada pelo app — cobre os três tipos (normal,
    ondulação, situação especial) no mesmo registro, já que eles
    compartilham quase todos os campos (foto, GPS, horário, estação).
    """

    __tablename__ = "leituras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    estacao_nome: Mapped[str] = mapped_column(String, default="Rio Meia Ponte — Goiânia")
    estacao_codigo: Mapped[str] = mapped_column(String, default="RMP-04")
    observador: Mapped[str] = mapped_column(String, default="OBS-04471")

    # normal | ondulacao | especial
    tipo: Mapped[str] = mapped_column(String, default="normal")
    # processando | aguardando_confirmacao | confirmada
    status: Mapped[str] = mapped_column(String, default="processando")

    # a foto fica salva no próprio banco (coluna binária) — não em disco —
    # pra funcionar também quando a API está hospedada na nuvem (onde o
    # disco do servidor não é permanente). `foto_url` guarda a rota da API
    # que devolve essa foto (ex.: /leituras/42/foto), não um caminho de
    # arquivo.
    foto_url: Mapped[str | None] = mapped_column(String, nullable=True)
    foto_dado: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    foto_mime: Mapped[str | None] = mapped_column(String, nullable=True)

    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    capturado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    distancia_estacao_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    localizacao_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    condicao_luz: Mapped[str | None] = mapped_column(String, nullable=True)

    # sugestão da "IA" (mock por enquanto) — campos já usados pelas
    # telas atuais do app
    cota_sugerida: Mapped[float | None] = mapped_column(Float, nullable=True)
    confianca: Mapped[str | None] = mapped_column(String, nullable=True)  # alta | media

    # resposta completa do motor de IA (seção 5.4 do documento técnico)
    # — guardada já no formato que o motor real vai devolver no futuro,
    # mesmo o app ainda não exibindo todos esses campos
    numero_identificador: Mapped[str | None] = mapped_column(String, nullable=True)
    limite_inferior_cm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    limite_superior_cm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    leitura_segmento_cm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    contato_com_agua: Mapped[str | None] = mapped_column(String, nullable=True)  # DETECTADO | NAO_DETECTADO
    requer_confirmacao_humana: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    # preenchidos na confirmação, dependendo do tipo
    cota_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    cota_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    cota_confirmada: Mapped[float | None] = mapped_column(Float, nullable=True)
    situacao_especial: Mapped[str | None] = mapped_column(String, nullable=True)
    observacao: Mapped[str | None] = mapped_column(Text, nullable=True)

    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)
    confirmado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Observador(Base):
    """
    Observador cadastrado — quem faz as leituras em campo. O cadastro em
    si (matrícula, nome, senha) é feito manualmente pela API (`/docs`),
    porque o observador já vem contratado/cadastrado pelo sistema da ANA;
    o app só usa isso pra validar o login (`POST /login`).
    """

    __tablename__ = "observadores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    matricula: Mapped[str] = mapped_column(String, unique=True, index=True)
    nome: Mapped[str] = mapped_column(String)
    senha_hash: Mapped[str] = mapped_column(String)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)

    # proteção contra força bruta no login — ver POST /login em main.py
    tentativas_falhas: Mapped[int] = mapped_column(Integer, default=0)
    bloqueado_ate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Problema(Base):
    __tablename__ = "problemas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    estacao_nome: Mapped[str] = mapped_column(String, default="Rio Meia Ponte — Goiânia")
    estacao_codigo: Mapped[str] = mapped_column(String, default="RMP-04")

    tipo: Mapped[str] = mapped_column(String)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    urgente: Mapped[bool] = mapped_column(Boolean, default=False)
    foto_url: Mapped[str | None] = mapped_column(String, nullable=True)

    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)
