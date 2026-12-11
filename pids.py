# -*- coding: utf-8 -*-
"""PIDs padrão SAE J1979 (modo 01) - válidos para qualquer veículo OBD-II/EOBD/OBD-BR."""

TEXTO_COMBUSTIVEL = {
    0: "N/D", 1: "Gasolina", 2: "Metanol", 3: "Etanol", 4: "Diesel", 5: "GLP", 6: "GNV",
    7: "Propano", 8: "Elétrico", 9: "Bicombustível gasolina", 10: "Bicombustível metanol",
    11: "Bicombustível etanol", 12: "Bicombustível GLP", 13: "Bicombustível GNV",
    14: "Bicombustível propano", 15: "Bicombustível elétrico", 16: "Bicombustível elétrico/combustão",
    17: "Híbrido gasolina", 18: "Híbrido etanol", 19: "Híbrido diesel",
}


class PID:
    def __init__(self, pid, nome, unidade, n, fn, vmin=0, vmax=100, fmt=None):
        self.pid, self.nome, self.unidade, self.n, self.fn = pid, nome, unidade, n, fn
        self.vmin, self.vmax, self.fmt = vmin, vmax, fmt


PIDS = {}


def _p(*a, **k):
    p = PID(*a, **k)
    PIDS[p.pid] = p


_w = lambda d: d[0] * 256 + d[1]

_p(0x04, "Carga calculada do motor", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x05, "Temperatura do líquido de arrefecimento", "°C", 1, lambda d: d[0] - 40, -40, 215)
_p(0x06, "Correção curto prazo - banco 1", "%", 1, lambda d: (d[0] - 128) * 100 / 128, -100, 100)
_p(0x07, "Correção longo prazo - banco 1", "%", 1, lambda d: (d[0] - 128) * 100 / 128, -100, 100)
_p(0x08, "Correção curto prazo - banco 2", "%", 1, lambda d: (d[0] - 128) * 100 / 128, -100, 100)
_p(0x09, "Correção longo prazo - banco 2", "%", 1, lambda d: (d[0] - 128) * 100 / 128, -100, 100)
_p(0x0A, "Pressão do combustível", "kPa", 1, lambda d: d[0] * 3, 0, 765)
_p(0x0B, "Pressão absoluta do coletor (MAP)", "kPa", 1, lambda d: d[0], 0, 255)
_p(0x0C, "Rotação do motor", "rpm", 2, lambda d: _w(d) / 4, 0, 8000)
_p(0x0D, "Velocidade do veículo", "km/h", 1, lambda d: d[0], 0, 255)
_p(0x0E, "Avanço de ignição", "°", 1, lambda d: d[0] / 2 - 64, -64, 64)
_p(0x0F, "Temperatura do ar de admissão", "°C", 1, lambda d: d[0] - 40, -40, 215)
_p(0x10, "Fluxo de ar (MAF)", "g/s", 2, lambda d: _w(d) / 100, 0, 655)
_p(0x11, "Posição do acelerador", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x14, "Sonda lambda B1S1 (tensão)", "V", 2, lambda d: d[0] / 200, 0, 1.275)
_p(0x15, "Sonda lambda B1S2 (tensão)", "V", 2, lambda d: d[0] / 200, 0, 1.275)
_p(0x24, "Sonda lambda B1S1 (λ)", "λ", 4, lambda d: _w(d) * 2 / 65536, 0, 2)
_p(0x25, "Sonda lambda B1S2 (λ)", "λ", 4, lambda d: _w(d) * 2 / 65536, 0, 2)
_p(0x34, "Sonda lambda B1S1 (λ, corrente)", "λ", 4, lambda d: _w(d) * 2 / 65536, 0, 2)
_p(0x1F, "Tempo desde a partida", "s", 2, lambda d: _w(d), 0, 65535)
_p(0x21, "Distância com MIL acesa", "km", 2, lambda d: _w(d), 0, 65535)
_p(0x22, "Pressão do trilho (relativa ao coletor)", "kPa", 2, lambda d: _w(d) * 0.079, 0, 5177)
_p(0x23, "Pressão do trilho (injeção direta)", "kPa", 2, lambda d: _w(d) * 10, 0, 655350)
_p(0x2C, "EGR comandado", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x2D, "Erro EGR", "%", 1, lambda d: d[0] * 100 / 128 - 100, -100, 100)
_p(0x2E, "Purga EVAP comandada", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x2F, "Nível de combustível", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x30, "Aquecimentos desde apagar falhas", "", 1, lambda d: d[0], 0, 255)
_p(0x31, "Distância desde apagar falhas", "km", 2, lambda d: _w(d), 0, 65535)
_p(0x33, "Pressão barométrica", "kPa", 1, lambda d: d[0], 0, 255)
_p(0x3C, "Temp. catalisador B1S1", "°C", 2, lambda d: _w(d) / 10 - 40, -40, 6513)
_p(0x3D, "Temp. catalisador B2S1", "°C", 2, lambda d: _w(d) / 10 - 40, -40, 6513)
_p(0x3E, "Temp. catalisador B1S2", "°C", 2, lambda d: _w(d) / 10 - 40, -40, 6513)
_p(0x3F, "Temp. catalisador B2S2", "°C", 2, lambda d: _w(d) / 10 - 40, -40, 6513)
_p(0x42, "Tensão do módulo de controle", "V", 2, lambda d: _w(d) / 1000, 0, 20)
_p(0x43, "Carga absoluta do motor", "%", 2, lambda d: _w(d) * 100 / 255, 0, 25700)
_p(0x44, "Razão de equivalência comandada (lambda)", "λ", 2, lambda d: _w(d) * 2 / 65536, 0, 2)
_p(0x45, "Posição relativa do acelerador", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x46, "Temperatura ambiente", "°C", 1, lambda d: d[0] - 40, -40, 215)
_p(0x47, "Posição absoluta do acelerador B", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x49, "Posição do pedal D", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x4A, "Posição do pedal E", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x4C, "Atuador do acelerador comandado", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x4D, "Tempo com MIL acesa", "min", 2, lambda d: _w(d), 0, 65535)
_p(0x4E, "Tempo desde apagar falhas", "min", 2, lambda d: _w(d), 0, 65535)
_p(0x51, "Tipo de combustível", "", 1, lambda d: d[0], 0, 23,
   fmt=lambda v: TEXTO_COMBUSTIVEL.get(int(v), str(int(v))))
_p(0x52, "Percentual de etanol", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x59, "Pressão absoluta do trilho", "kPa", 2, lambda d: _w(d) * 10, 0, 655350)
_p(0x5A, "Posição relativa do pedal", "%", 1, lambda d: d[0] * 100 / 255)
_p(0x5C, "Temperatura do óleo do motor", "°C", 1, lambda d: d[0] - 40, -40, 210)
_p(0x5D, "Ângulo de injeção", "°", 2, lambda d: _w(d) / 128 - 210, -210, 302)
_p(0x5E, "Consumo de combustível", "L/h", 2, lambda d: _w(d) / 20, 0, 3277)
_p(0x61, "Torque solicitado pelo condutor", "%", 1, lambda d: d[0] - 125, -125, 130)
_p(0x62, "Torque real do motor", "%", 1, lambda d: d[0] - 125, -125, 130)
_p(0x63, "Torque de referência do motor", "Nm", 2, lambda d: _w(d), 0, 65535)


def decodificar_prontidao(d):
    """Decodifica PID 01 01 -> (mil_acesa, n_dtc, [(monitor, estado)])."""
    if len(d) < 4:
        return False, 0, []
    a, b, c, dd = d[0], d[1], d[2], d[3]
    mil, n = bool(a & 0x80), a & 0x7F
    itens = []

    def estado(disp, incompleto):
        return "N/A" if not disp else ("Incompleto" if incompleto else "Pronto")

    for bit, nome in ((0, "Falha de ignição"), (1, "Sistema de combustível"), (2, "Componentes abrangentes")):
        itens.append((nome, estado(b & (1 << bit), b & (1 << (bit + 4)))))
    diesel = bool(b & 0x08)
    if diesel:
        nomes = {0: "Catalisador NMHC", 1: "Catalisador NOx/SCR", 3: "Pressão de turbo",
                 5: "Sensor de gases de escape", 6: "Filtro de particulado", 7: "EGR/VVT"}
    else:
        nomes = {0: "Catalisador", 1: "Catalisador aquecido", 2: "Sistema EVAP", 3: "Ar secundário",
                 4: "Ar-condicionado", 5: "Sonda lambda", 6: "Aquecedor da sonda", 7: "EGR/VVT"}
    for bit, nome in nomes.items():
        itens.append((nome, estado(c & (1 << bit), dd & (1 << bit))))
    return mil, n, itens
