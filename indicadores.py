# -*- coding: utf-8 -*-
"""Catálogo de indicadores disponíveis para os painéis."""


class Ind:
    def __init__(self, chave, titulo, un, vmin, vmax, alerta, casas, icone, cor, pid=None, deps=()):
        self.chave, self.titulo, self.un, self.vmin, self.vmax = chave, titulo, un, vmin, vmax
        self.alerta, self.casas, self.icone, self.cor, self.pid, self.deps = alerta, casas, icone, cor, pid, deps

    @property
    def pids(self):
        return ([self.pid] if self.pid is not None else []) + list(self.deps)


LISTA = [
    Ind("rpm", "Rotação", "rpm", 0, 8000, 0.85, 0, "rpm", "vermelho", 0x0C),
    Ind("vel", "Velocidade", "km/h", 0, 240, None, 0, "velocidade", "azul", 0x0D),
    Ind("temp", "Arrefecimento", "°C", 40, 130, 0.9, 0, "termometro", "laranja", 0x05),
    Ind("carga", "Carga do motor", "%", 0, 100, None, 0, "carga", "amarelo", 0x04),
    Ind("acel", "Acelerador", "%", 0, 100, None, 0, "acelerador", "verde", 0x11),
    Ind("tensao", "Tensão", "V", 8, 16, None, 1, "bateria", "amarelo", 0x42),
    Ind("nivel", "Nível de combustível", "%", 0, 100, None, 0, "combustivel", "verde", 0x2F),
    Ind("cons", "Consumo estimado", "km/l", 0, 25, None, 1, "gota", "teal", None, (0x0D, 0x10, 0x52)),
    Ind("litros", "Combustível restante", "L", 0, None, None, 0, "combustivel", "verde", None, (0x2F,)),
    Ind("autonomia", "Autonomia", "km", 0, 800, None, 0, "velocidade", "indigo", None, (0x2F, 0x0D, 0x10, 0x52)),
    Ind("iat", "Ar de admissão", "°C", -10, 90, 0.9, 0, "ar", "ciano", 0x0F),
    Ind("map", "Pressão do coletor", "kPa", 0, 255, None, 0, "pressao", "roxo", 0x0B),
    Ind("maf", "Fluxo de ar", "g/s", 0, 300, None, 1, "ar", "ciano", 0x10),
    Ind("avanco", "Avanço de ignição", "°", -10, 50, None, 0, "pressao", "indigo", 0x0E),
    Ind("oleo", "Temp. do óleo", "°C", 40, 150, 0.9, 0, "termometro", "vermelho", 0x5C),
    Ind("ambiente", "Temp. externa", "°C", -10, 50, None, 0, "termometro", "ciano", 0x46),
    Ind("etanol", "Etanol no combustível", "%", 0, 100, None, 0, "folha", "verde", 0x52),
    Ind("lambda", "Lambda (λ)", "λ", 0.7, 1.3, None, 2, "ar", "roxo", None, (0x24, 0x34, 0x44)),
    Ind("sonda", "Sonda lambda B1S1", "V", 0, 1.2, None, 2, "ar", "roxo", 0x14),
    Ind("turbo", "Sobrealimentação", "kPa", 0, 200, None, 0, "pressao", "laranja", None, (0x0B, 0x33)),
    Ind("stft", "Correção curta", "%", -25, 25, None, 1, "grafico", "indigo", 0x06),
    Ind("ltft", "Correção longa", "%", -25, 25, None, 1, "grafico", "indigo", 0x07),
    Ind("baro", "Pressão barométrica", "kPa", 60, 110, None, 0, "pressao", "cinza", 0x33),
    Ind("vacuo", "Vácuo do coletor", "kPa", 0, 90, None, 0, "pressao", "teal", None, (0x0B, 0x33)),
]
POR_CHAVE = {i.chave: i for i in LISTA}
PADRAO = ["rpm", "vel", "temp", "carga", "acel", "tensao", "nivel", "cons"]
