"""
Hash de senha dos observadores.

Só biblioteca padrão do Python (PBKDF2-HMAC-SHA256 com salt aleatório por
observador) — sem precisar adicionar nenhuma dependência nova no
requirements.txt nem reconfigurar o deploy no Render.

O cadastro do observador é feito manualmente pela própria API (`/docs`),
não por uma tela no app: o observador já vem cadastrado pelo sistema da
ANA (quem contrata os observadores) — o app só precisa validar o login
contra esse cadastro.
"""

import hashlib
import hmac
import os
import re

_ITERACOES = 200_000
_SENHA_MIN_LEN = 8


def validar_senha_forte(senha: str) -> str | None:
    """Devolve None se a senha for forte o bastante, ou uma mensagem dizendo
    o que falta (usada no cadastro, pra barrar senha fraca antes de gerar o
    hash). Regra simples de propósito: tamanho mínimo + letra + número —
    dá pra reforçar depois sem quebrar quem já tem conta."""
    if len(senha) < _SENHA_MIN_LEN:
        return f"A senha precisa ter pelo menos {_SENHA_MIN_LEN} caracteres"
    if not re.search(r"[A-Za-z]", senha):
        return "A senha precisa ter pelo menos uma letra"
    if not re.search(r"[0-9]", senha):
        return "A senha precisa ter pelo menos um número"
    return None


def gerar_hash_senha(senha: str) -> str:
    sal = os.urandom(16)
    derivado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, _ITERACOES)
    return f"{sal.hex()}${derivado.hex()}"


def verificar_senha(senha: str, hash_armazenado: str) -> bool:
    try:
        sal_hex, derivado_hex = hash_armazenado.split("$", 1)
        sal = bytes.fromhex(sal_hex)
    except ValueError:
        return False
    derivado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, _ITERACOES)
    return hmac.compare_digest(derivado.hex(), derivado_hex)
