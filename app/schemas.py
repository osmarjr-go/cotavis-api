from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from .seguranca import validar_senha_forte

TipoLeitura = Literal["normal", "ondulacao", "especial"]
StatusLeitura = Literal["processando", "aguardando_confirmacao", "confirmada"]
Confianca = Literal["alta", "media"]
SituacaoEspecial = Literal["rio-seco", "rio-cortado", "regua-seca", "regua-coberta"]
ContatoComAgua = Literal["DETECTADO", "NAO_DETECTADO"]


class LeituraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    estacao_nome: str
    estacao_codigo: str
    observador: str
    tipo: TipoLeitura
    status: StatusLeitura
    foto_url: str | None
    latitude: float | None
    longitude: float | None
    capturado_em: datetime | None
    distancia_estacao_m: float | None
    localizacao_ok: bool | None
    condicao_luz: str | None
    cota_sugerida: float | None
    confianca: Confianca | None
    # resposta completa do motor de IA (seção 5.4 do documento técnico)
    numero_identificador: str | None
    limite_inferior_cm: int | None
    limite_superior_cm: int | None
    leitura_segmento_cm: int | None
    contato_com_agua: ContatoComAgua | None
    requer_confirmacao_humana: bool | None
    cota_min: float | None
    cota_max: float | None
    cota_confirmada: float | None
    situacao_especial: SituacaoEspecial | None
    observacao: str | None
    criado_em: datetime
    confirmado_em: datetime | None
    # nessa fase (modo mock, sem fila offline local) toda leitura que
    # chegou na API já está, por definição, sincronizada
    sincronizado: bool = True


class LeituraConfirmarIn(BaseModel):
    tipo: TipoLeitura = "normal"
    cota_confirmada: float | None = None
    cota_min: float | None = None
    cota_max: float | None = None
    situacao_especial: SituacaoEspecial | None = None
    observacao: str | None = None
    condicao_luz: str | None = None


class MotorIAOut(BaseModel):
    """
    Resposta no formato exato da seção 5.4 do documento técnico — o
    contrato que o Motor de IA real (YOLO11n/YOLO11s/YOLO26n + ensemble
    WBF + OCR) vai seguir. Serve de "prova" pra apresentação: mostra que
    a API já fala esse formato hoje (a partir do mock em app/mock_ai.py),
    isolado dos campos de controle da leitura (status de confirmação,
    GPS etc. — ver LeituraOut).
    """

    status: str
    numero_identificador: str | None
    limite_inferior_cm: int | None
    limite_superior_cm: int | None
    leitura_segmento_cm: int | None
    cota_calculada_cm: float | None
    cota_calculada_m: float | None
    contato_com_agua: ContatoComAgua | None
    confianca_leitura: Confianca | None
    requer_confirmacao_humana: bool | None


class ObservadorCadastroIn(BaseModel):
    matricula: str
    nome: str
    senha: str

    @field_validator("senha")
    @classmethod
    def _senha_forte(cls, valor: str) -> str:
        erro = validar_senha_forte(valor)
        if erro:
            raise ValueError(erro)
        return valor


class ObservadorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    matricula: str
    nome: str
    ativo: bool
    criado_em: datetime


class LoginIn(BaseModel):
    matricula: str
    senha: str


class ProblemaIn(BaseModel):
    tipo: str
    descricao: str | None = None
    urgente: bool = False


class ProblemaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    estacao_nome: str
    estacao_codigo: str
    tipo: str
    descricao: str | None
    urgente: bool
    foto_url: str | None
    criado_em: datetime
