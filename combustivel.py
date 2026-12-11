# -*- coding: utf-8 -*-
"""Identificação do combustível em uso (etanol %) e análise da mistura pela sonda lambda."""
import statistics

from pids import TEXTO_COMBUSTIVEL

D_GAS, D_ETOH = 0.745, 0.789   # densidade kg/L
A_GAS, A_ETOH = 14.7, 9.0      # relação estequiométrica ar/combustível


def densidade(e):
    return D_GAS * (1 - e) + D_ETOH * e


def afr_estequiometrico(e):
    """AFR estequiométrico da mistura gasolina/etanol (e = fração de etanol em volume)."""
    me, mg = e * D_ETOH, (1 - e) * D_GAS
    w = me / (me + mg)
    return 1.0 / (w / A_ETOH + (1 - w) / A_GAS)


def etanol_por_afr(afr):
    if afr >= afr_estequiometrico(0):
        return 0.0
    if afr <= afr_estequiometrico(1):
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if afr_estequiometrico(mid) > afr:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def estimar_etanol(maf, lph, lam):
    """maf (g/s), vazão de combustível (L/h) e lambda medido pela sonda -> fração de etanol (0-1) ou None."""
    if not maf or not lph or not lam or maf < 1 or lph < 0.3 or abs(lam - 1) > 0.15:
        return None
    e = 0.3
    for _ in range(12):
        gs = lph * densidade(e) * 1000 / 3600
        afr_st = (maf / gs) / lam          # AFR real = λ × AFR estequiométrico
        if not 7.5 < afr_st < 16.5:
            return None
        e = etanol_por_afr(afr_st)
    return e


def classificar(e):
    p = round(e * 100)
    if e < 0.05:
        return "Gasolina"
    if e >= 0.90:
        return "Etanol"
    if e <= 0.35:
        return f"Gasolina comum (≈E{p})"
    return f"Mistura gasolina + etanol (E{p})"


def lambda_medido(v):
    for pid in (0x24, 0x34):
        if v.get(pid):
            return v[pid]
    return v.get(0x44)


def identificar(v, historico):
    """v = dict de valores por PID. 'historico' (deque) suaviza a estimativa."""
    if v.get(0x52) is not None:
        e = v[0x52] / 100
        return dict(texto=classificar(e), etanol=e * 100, conf="Alta",
                    fonte="Leitura direta da ECU (percentual de etanol)")
    est = estimar_etanol(v.get(0x10), v.get(0x5E), lambda_medido(v))
    if est is not None:
        historico.append(est)
    if len(historico) >= 8:
        e = statistics.median(historico)
        return dict(texto=classificar(e), etanol=e * 100, conf="Média",
                    fonte="Estimado pela sonda lambda + consumo (fluxo de ar e vazão de combustível)")
    if v.get(0x51) is not None:
        return dict(texto=TEXTO_COMBUSTIVEL.get(int(v[0x51]), "Desconhecido"), etanol=None, conf="Média",
                    fonte="Tipo de combustível informado pela ECU")
    return dict(texto="Não identificado", etanol=None, conf="—",
                fonte="Este veículo não informa o etanol nem a vazão de combustível. Com o motor em marcha "
                      "o programa continua tentando estimar pela sonda lambda.")


def status_mistura(lam, stft, ltft):
    """-> (texto, cor_ios)"""
    if lam is None:
        return "Sem leitura da sonda", "cinza"
    if lam < 0.97:
        t, c = "Mistura RICA", "laranja"
    elif lam > 1.03:
        t, c = "Mistura POBRE", "azul"
    else:
        t, c = "Mistura ideal (λ≈1)", "verde"
    if stft is not None and ltft is not None and abs(stft + ltft) > 15:
        t += " — correção alta"
        c = "vermelho"
    return t, c
