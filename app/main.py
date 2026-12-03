import asyncio
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import models, schemas
from .config import ESTACAO_ATUAL, TEMPO_PROCESSAMENTO_MOCK_S
from .database import Base, engine, get_db
from .geo import avaliar_localizacao
from .mock_ai import executar_motor_ia
from .seguranca import gerar_hash_senha, verificar_senha

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CotaVis API (modo mock)",
    description=(
        "API do CotaVis — PI-1, Tecnologia em IA (SENAI FATESG). "
        "Esta é a versão mock: os endpoints e o modelo de dados já são os "
        "reais, mas a estimativa de cota ainda vem de uma função "
        "determinística (app/mock_ai.py), não do pipeline de visão "
        "computacional (que é trabalho de próximos períodos)."
    ),
    version="0.1.0",
)

# Liberado pra qualquer origem: em sala de aula o tablet acessa pelo IP
# local da rede/hotspot, então não vale a pena restringir CORS aqui.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok", "estacao": ESTACAO_ATUAL["nome"]}


def _detectar_mime(foto: UploadFile) -> str:
    if foto.content_type:
        return foto.content_type
    if foto.filename and "." in foto.filename:
        extensao = foto.filename.rsplit(".", 1)[-1].lower()
        if extensao in ("jpg", "jpeg"):
            return "image/jpeg"
        if extensao == "png":
            return "image/png"
    return "image/jpeg"


def _parse_capturado_em(capturedAt: str | None) -> datetime | None:
    if not capturedAt:
        return None
    try:
        return datetime.fromtimestamp(int(capturedAt) / 1000, tz=timezone.utc)
    except (ValueError, OverflowError):
        return None


@app.post("/observadores", response_model=schemas.ObservadorOut)
def cadastrar_observador(dados: schemas.ObservadorCadastroIn, db: Session = Depends(get_db)):
    """
    Cadastro de observador — feito manualmente aqui pelo `/docs`, não por
    uma tela do app: o observador já vem cadastrado pela ANA (quem
    contrata os observadores). O app só consome `POST /login` em cima
    desse cadastro.
    """
    ja_existe = db.execute(
        select(models.Observador).where(models.Observador.matricula == dados.matricula)
    ).scalar_one_or_none()
    if ja_existe is not None:
        raise HTTPException(status_code=400, detail="Já existe um observador com essa matrícula")

    observador = models.Observador(
        matricula=dados.matricula,
        nome=dados.nome,
        senha_hash=gerar_hash_senha(dados.senha),
    )
    db.add(observador)
    db.commit()
    db.refresh(observador)
    return observador


# proteção contra força bruta: depois de várias senhas erradas seguidas,
# a conta fica temporariamente bloqueada antes de aceitar nova tentativa
LIMITE_TENTATIVAS_LOGIN = 5
BLOQUEIO_LOGIN_MINUTOS = 15


@app.post("/login", response_model=schemas.ObservadorOut)
def login(dados: schemas.LoginIn, db: Session = Depends(get_db)):
    """
    Tela de Login do app — valida matrícula + senha contra o cadastro.

    Depois de `LIMITE_TENTATIVAS_LOGIN` senhas erradas seguidas, bloqueia a
    conta por `BLOQUEIO_LOGIN_MINUTOS` minutos (dificulta tentar adivinhar
    a senha por força bruta). Autenticação em dois fatores (2FA) ficou
    combinada como próximo passo, fora do escopo deste PI.
    """
    observador = db.execute(
        select(models.Observador).where(models.Observador.matricula == dados.matricula)
    ).scalar_one_or_none()

    agora = datetime.now(timezone.utc)

    if observador is not None and observador.bloqueado_ate is not None and observador.bloqueado_ate > agora:
        minutos_restantes = max(1, int((observador.bloqueado_ate - agora).total_seconds() // 60) + 1)
        raise HTTPException(
            status_code=403,
            detail=f"Conta bloqueada por excesso de tentativas. Tente novamente em {minutos_restantes} min.",
        )

    senha_confere = (
        observador is not None
        and observador.ativo
        and verificar_senha(dados.senha, observador.senha_hash)
    )

    if not senha_confere:
        if observador is not None:
            observador.tentativas_falhas += 1
            if observador.tentativas_falhas >= LIMITE_TENTATIVAS_LOGIN:
                observador.bloqueado_ate = agora + timedelta(minutes=BLOQUEIO_LOGIN_MINUTOS)
                observador.tentativas_falhas = 0
            db.commit()
        raise HTTPException(status_code=401, detail="Matrícula ou senha incorretos")

    observador.tentativas_falhas = 0
    observador.bloqueado_ate = None
    db.commit()
    db.refresh(observador)
    return observador


@app.post("/leituras", response_model=schemas.LeituraOut)
async def criar_leitura(
    foto: UploadFile,
    latitude: str | None = Form(default=None),
    longitude: str | None = Form(default=None),
    capturedAt: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    """
    Recebe a foto + metadados capturados na tela de Captura, "processa"
    (mock) e devolve a leitura já com a cota sugerida — equivalente ao
    que a tela de Processando espera receber antes de ir pra Confirmação.
    """
    conteudo = await foto.read()
    foto_mime = _detectar_mime(foto)

    lat = float(latitude) if latitude else None
    lon = float(longitude) if longitude else None
    distancia, localizacao_ok = avaliar_localizacao(lat, lon)

    # simula o tempo do processamento de imagem de verdade
    await asyncio.sleep(TEMPO_PROCESSAMENTO_MOCK_S)

    # chama o "motor de IA" (mock por enquanto — seção 5.4 do documento
    # técnico) e já guarda a resposta completa dele, não só a cota
    resultado_ia = executar_motor_ia(conteudo)

    leitura = models.Leitura(
        estacao_nome=ESTACAO_ATUAL["nome"],
        estacao_codigo=ESTACAO_ATUAL["codigo"],
        status="aguardando_confirmacao",
        foto_dado=conteudo,
        foto_mime=foto_mime,
        latitude=lat,
        longitude=lon,
        capturado_em=_parse_capturado_em(capturedAt),
        distancia_estacao_m=distancia,
        localizacao_ok=localizacao_ok,
        cota_sugerida=resultado_ia["cota_calculada_cm"],
        confianca=resultado_ia["confianca_leitura"],
        numero_identificador=resultado_ia["numero_identificador"],
        limite_inferior_cm=resultado_ia["limite_inferior_cm"],
        limite_superior_cm=resultado_ia["limite_superior_cm"],
        leitura_segmento_cm=resultado_ia["leitura_segmento_cm"],
        contato_com_agua=resultado_ia["contato_com_agua"],
        requer_confirmacao_humana=resultado_ia["requer_confirmacao_humana"],
    )
    db.add(leitura)
    db.commit()
    db.refresh(leitura)

    # só dá pra montar a rota da foto depois do insert, porque ela usa o
    # id gerado pelo banco
    leitura.foto_url = f"/leituras/{leitura.id}/foto"
    db.commit()
    db.refresh(leitura)
    return leitura


def _buscar_leitura_ou_404(db: Session, leitura_id: int) -> models.Leitura:
    leitura = db.get(models.Leitura, leitura_id)
    if leitura is None:
        raise HTTPException(status_code=404, detail="Leitura não encontrada")
    return leitura


@app.post("/leituras/{leitura_id}/confirmar", response_model=schemas.LeituraOut)
def confirmar_leitura(
    leitura_id: int,
    dados: schemas.LeituraConfirmarIn,
    db: Session = Depends(get_db),
):
    leitura = _buscar_leitura_ou_404(db, leitura_id)

    leitura.tipo = dados.tipo
    leitura.condicao_luz = dados.condicao_luz
    leitura.observacao = dados.observacao

    if dados.tipo == "ondulacao":
        leitura.cota_min = dados.cota_min
        leitura.cota_max = dados.cota_max
        if dados.cota_min is not None and dados.cota_max is not None:
            # mesma fórmula da Cartilha do Observador: (mín. + máx.) ÷ 2
            leitura.cota_confirmada = round((dados.cota_min + dados.cota_max) / 2, 1)
    elif dados.tipo == "especial":
        leitura.situacao_especial = dados.situacao_especial
        leitura.cota_confirmada = None
    else:
        leitura.cota_confirmada = dados.cota_confirmada

    leitura.status = "confirmada"
    leitura.confirmado_em = datetime.now(timezone.utc)

    db.commit()
    db.refresh(leitura)
    return leitura


@app.get("/leituras", response_model=list[schemas.LeituraOut])
def listar_leituras(limit: int = 50, db: Session = Depends(get_db)):
    stmt = select(models.Leitura).order_by(models.Leitura.criado_em.desc()).limit(limit)
    return db.execute(stmt).scalars().all()


@app.get("/leituras/{leitura_id}", response_model=schemas.LeituraOut)
def obter_leitura(leitura_id: int, db: Session = Depends(get_db)):
    return _buscar_leitura_ou_404(db, leitura_id)


@app.get("/leituras/{leitura_id}/foto")
def obter_foto_leitura(leitura_id: int, db: Session = Depends(get_db)):
    """Devolve os bytes da foto guardada no banco (campo `foto_url`)."""
    leitura = _buscar_leitura_ou_404(db, leitura_id)
    if not leitura.foto_dado:
        raise HTTPException(status_code=404, detail="Foto não encontrada")
    return Response(content=leitura.foto_dado, media_type=leitura.foto_mime or "image/jpeg")


@app.get("/leituras/{leitura_id}/motor-ia", response_model=schemas.MotorIAOut)
def obter_resultado_motor_ia(leitura_id: int, db: Session = Depends(get_db)):
    """
    Devolve só a resposta do motor de IA — no formato exato da seção 5.4
    do documento técnico, sem os campos de controle da leitura (status de
    confirmação, GPS etc.). Pensado pra demonstração ao vivo: mostra,
    isolado, o contrato que o pipeline real de visão computacional vai
    seguir (hoje preenchido pelo mock em app/mock_ai.py).
    """
    leitura = _buscar_leitura_ou_404(db, leitura_id)
    cota = leitura.cota_sugerida
    return {
        "status": "AGUARDANDO_CONFIRMACAO" if leitura.requer_confirmacao_humana else "OK",
        "numero_identificador": leitura.numero_identificador,
        "limite_inferior_cm": leitura.limite_inferior_cm,
        "limite_superior_cm": leitura.limite_superior_cm,
        "leitura_segmento_cm": leitura.leitura_segmento_cm,
        "cota_calculada_cm": cota,
        "cota_calculada_m": round(cota / 100, 2) if cota is not None else None,
        "contato_com_agua": leitura.contato_com_agua,
        "confianca_leitura": leitura.confianca,
        "requer_confirmacao_humana": leitura.requer_confirmacao_humana,
    }


@app.delete("/admin/limpar-testes")
def limpar_dados_de_teste(confirmar: str = "", db: Session = Depends(get_db)):
    """
    Apaga TODAS as leituras e problemas do banco — endpoint só para uso
    durante os testes/demonstração do PI-1, não existiria assim num
    sistema em produção de verdade. Exige `?confirmar=sim` na URL pra
    evitar apagar os dados sem querer.
    """
    if confirmar != "sim":
        raise HTTPException(
            status_code=400,
            detail="Chame com ?confirmar=sim para apagar todas as leituras e problemas",
        )
    leituras_apagadas = db.query(models.Leitura).count()
    problemas_apagados = db.query(models.Problema).count()
    # TRUNCATE em vez de DELETE: além de apagar as linhas, reinicia o
    # contador de id (RESTART IDENTITY) — importante pra demonstração,
    # pra próxima leitura nascer com id 1 de novo, não continuar de onde
    # parou. Não afeta a tabela de observadores (cadastro/login seguem
    # intactos).
    db.execute(text("TRUNCATE TABLE leituras, problemas RESTART IDENTITY"))
    db.commit()
    return {
        "status": "ok",
        "leituras_apagadas": leituras_apagadas,
        "problemas_apagados": problemas_apagados,
    }


@app.post("/problemas", response_model=schemas.ProblemaOut)
def reportar_problema(dados: schemas.ProblemaIn, db: Session = Depends(get_db)):
    problema = models.Problema(
        estacao_nome=ESTACAO_ATUAL["nome"],
        estacao_codigo=ESTACAO_ATUAL["codigo"],
        tipo=dados.tipo,
        descricao=dados.descricao,
        urgente=dados.urgente,
    )
    db.add(problema)
    db.commit()
    db.refresh(problema)
    return problema


@app.get("/problemas", response_model=list[schemas.ProblemaOut])
def listar_problemas(limit: int = 50, db: Session = Depends(get_db)):
    stmt = select(models.Problema).order_by(models.Problema.criado_em.desc()).limit(limit)
    return db.execute(stmt).scalars().all()
