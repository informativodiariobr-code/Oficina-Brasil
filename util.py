# -*- coding: utf-8 -*-
"""Utilitários: caminhos, JSON e avaliador seguro de fórmulas."""
import ast
import json
import operator
import os
import sys
import unicodedata

APP_ID = "OBDStudioBrasil"


def pasta_app():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def pasta_usuario():
    appdata = os.environ.get("APPDATA")
    base = os.path.join(appdata, APP_ID) if appdata else os.path.join(os.path.expanduser("~"), "." + APP_ID)
    os.makedirs(base, exist_ok=True)
    return base


def ler_json(caminho, padrao):
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return padrao


def salvar_json(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def slug(texto):
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return "".join(c if c.isalnum() else "-" for c in t.lower()).strip("-")


_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.LShift: operator.lshift, ast.RShift: operator.rshift,
    ast.BitAnd: operator.and_, ast.BitOr: operator.or_, ast.BitXor: operator.xor,
}


def avaliar_formula(expr, dados):
    """Avalia fórmulas como '(A*256+B)/4 - 40'. A=dados[0], B=dados[1]... Sem eval()."""
    vars_ = {chr(65 + i): v for i, v in enumerate(dados[:8])}

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.Name) and n.id in vars_:
            return vars_[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        raise ValueError("Fórmula inválida: " + expr)

    return ev(ast.parse(str(expr).strip().replace(",", "."), mode="eval"))
