# -*- coding: utf-8 -*-
"""Ícones vetoriais coloridos estilo iOS, desenhados com Pillow (nenhum arquivo de imagem necessário)."""
import math

try:
    from PIL import Image, ImageDraw
except Exception:  # Pillow ausente: o app funciona sem ícones
    Image = ImageDraw = None

IOS = {"azul": "#0A84FF", "verde": "#30D158", "laranja": "#FF9F0A", "vermelho": "#FF453A", "roxo": "#BF5AF2",
       "rosa": "#FF375F", "ciano": "#64D2FF", "amarelo": "#FFD60A", "indigo": "#5E5CE6", "cinza": "#8E8E93",
       "teal": "#40C8E0"}
B = (255, 255, 255, 255)
S = 256


def cor_hex(c):
    return IOS.get(c, c)


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def disponivel():
    return Image is not None


def _gauge(d, c, ang):
    d.arc((46, 46, 210, 210), 150, 30, fill=B, width=18)
    a = math.radians(ang)
    d.line((128, 136, 128 + 62 * math.cos(a), 136 + 62 * math.sin(a)), fill=B, width=14)
    d.ellipse((112, 120, 144, 152), fill=B)


def _engrenagem(d, c):
    for k in range(8):
        a = math.radians(k * 45)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for r, w in ((60, -18), (60, 18), (104, 18), (104, -18)):
            pts.append((128 + r * ca - w * sa, 128 + r * sa + w * ca))
        d.polygon(pts, fill=B)
    d.ellipse((56, 56, 200, 200), fill=B)
    d.ellipse((100, 100, 156, 156), fill=c)


def _ar(d, c):
    for y in (84, 128, 172):
        d.arc((40, y - 22, 100, y + 22), 180, 360, fill=B, width=12)
        d.arc((100, y - 22, 160, y + 22), 0, 180, fill=B, width=12)
        d.arc((160, y - 22, 216, y + 22), 180, 360, fill=B, width=12)


G = {
    "rpm": lambda d, c: _gauge(d, c, -50),
    "velocidade": lambda d, c: _gauge(d, c, -125),
    "pressao": lambda d, c: (d.ellipse((50, 50, 206, 206), outline=B, width=16),
                             d.line((128, 128, 170, 92), fill=B, width=14), d.ellipse((112, 112, 144, 144), fill=B)),
    "termometro": lambda d, c: (d.rounded_rectangle((106, 40, 150, 160), radius=22, fill=B),
                                d.ellipse((84, 128, 172, 216), fill=B),
                                d.rounded_rectangle((120, 70, 136, 168), radius=8, fill=c),
                                d.ellipse((106, 150, 150, 194), fill=c),
                                d.rounded_rectangle((122, 106, 134, 170), radius=6, fill=B),
                                d.ellipse((110, 154, 146, 190), fill=B)),
    "carga": lambda d, c: d.polygon([(144, 36), (74, 148), (120, 148), (104, 220), (182, 104), (136, 104)], fill=B),
    "acelerador": lambda d, c: (d.polygon([(96, 46), (160, 46), (186, 210), (82, 210)], fill=B),
                                [d.line((100, y, 168, y), fill=c, width=10) for y in (96, 136, 176)]),
    "bateria": lambda d, c: (d.rounded_rectangle((38, 84, 198, 180), radius=18, outline=B, width=14),
                             d.rectangle((204, 116, 222, 148), fill=B), d.rectangle((62, 106, 132, 158), fill=B)),
    "combustivel": lambda d, c: (d.rounded_rectangle((58, 48, 148, 206), radius=12, fill=B),
                                 d.rectangle((78, 72, 128, 112), fill=c),
                                 d.line([(148, 92), (186, 92), (186, 164)], fill=B, width=14, joint="curve"),
                                 d.ellipse((174, 152, 198, 176), fill=B), d.rectangle((46, 200, 160, 216), fill=B)),
    "gota": lambda d, c: (d.ellipse((72, 92, 184, 204), fill=B), d.polygon([(128, 32), (76, 138), (180, 138)], fill=B)),
    "folha": lambda d, c: (d.polygon([(56, 200), (62, 110), (120, 56), (204, 52), (198, 134), (140, 194)], fill=B),
                           d.line((62, 196, 150, 108), fill=c, width=10)),
    "ar": _ar,
    "alerta": lambda d, c: (d.polygon([(128, 38), (226, 214), (30, 214)], fill=B),
                            d.rounded_rectangle((117, 96, 139, 158), radius=9, fill=c), d.ellipse((115, 172, 141, 198), fill=c)),
    "check": lambda d, c: (d.line([(58, 136), (108, 186), (202, 78)], fill=B, width=28, joint="curve"),
                           d.ellipse((44, 122, 72, 150), fill=B), d.ellipse((188, 64, 216, 92), fill=B)),
    "carro": lambda d, c: (d.rounded_rectangle((32, 118, 224, 186), radius=26, fill=B),
                           d.polygon([(76, 124), (102, 74), (170, 74), (198, 124)], fill=B),
                           d.polygon([(108, 88), (124, 88), (124, 118), (90, 118)], fill=c),
                           d.polygon([(136, 88), (164, 88), (182, 118), (136, 118)], fill=c),
                           d.ellipse((56, 158, 104, 206), fill=c, outline=B, width=10),
                           d.ellipse((152, 158, 200, 206), fill=c, outline=B, width=10)),
    "engrenagem": _engrenagem,
    "terminal": lambda d, c: (d.line([(64, 84), (116, 128), (64, 172)], fill=B, width=18, joint="curve"),
                              d.line((138, 176, 196, 176), fill=B, width=18)),
    "ajuda": lambda d, c: (d.arc((78, 48, 178, 148), 180, 60, fill=B, width=20),
                           d.line([(153, 141), (128, 160), (128, 172)], fill=B, width=20),
                           d.ellipse((114, 188, 142, 216), fill=B)),
    "info": lambda d, c: (d.ellipse((110, 50, 146, 86), fill=B), d.rounded_rectangle((112, 106, 144, 206), radius=12, fill=B)),
    "grafico": lambda d, c: (d.line([(48, 184), (96, 120), (140, 152), (208, 70)], fill=B, width=18, joint="curve"),
                             [d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=B) for x, y in ((48, 184), (96, 120), (140, 152), (208, 70))]),
    "prancheta": lambda d, c: (d.rounded_rectangle((60, 50, 196, 214), radius=18, fill=B),
                               d.rounded_rectangle((98, 34, 158, 68), radius=10, fill=B, outline=c, width=6),
                               [d.line((86, y, 170, y), fill=c, width=10) for y in (104, 136, 168)]),
    "bluetooth": lambda d, c: d.line([(92, 92), (166, 164), (128, 202), (128, 54), (166, 92), (92, 164)], fill=B, width=14, joint="curve"),
    "lixo": lambda d, c: (d.rounded_rectangle((80, 98, 176, 212), radius=12, fill=B),
                          d.rounded_rectangle((62, 76, 194, 94), radius=8, fill=B),
                          d.rounded_rectangle((102, 52, 154, 80), radius=8, fill=B),
                          [d.line((x, 120, x, 192), fill=c, width=8) for x in (106, 128, 150)]),
    "busca": lambda d, c: (d.ellipse((46, 46, 160, 160), outline=B, width=18), d.line((148, 148, 208, 208), fill=B, width=24)),
    "rec": lambda d, c: d.ellipse((58, 58, 198, 198), fill=B),
    "stop": lambda d, c: d.rounded_rectangle((64, 64, 192, 192), radius=22, fill=B),
    "salvar": lambda d, c: (d.line((128, 44, 128, 148), fill=B, width=22), d.polygon([(72, 126), (184, 126), (128, 194)], fill=B),
                            d.line((56, 214, 200, 214), fill=B, width=18)),
    "pasta": lambda d, c: d.polygon([(38, 70), (100, 70), (122, 98), (218, 98), (218, 198), (38, 198)], fill=B),
    "atualizar": lambda d, c: (d.arc((52, 52, 204, 204), 40, 320, fill=B, width=20),
                               d.polygon([(168, 32), (222, 96), (140, 108)], fill=B)),
    "enviar": lambda d, c: d.polygon([(38, 126), (220, 44), (178, 212), (122, 152)], fill=B),
    "globo": lambda d, c: (d.ellipse((48, 48, 208, 208), outline=B, width=14), d.ellipse((96, 48, 160, 208), outline=B, width=12),
                           d.line((48, 128, 208, 128), fill=B, width=12)),
    "paleta": lambda d, c: (d.ellipse((44, 44, 212, 212), fill=B),
                            [d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=c) for x, y in ((92, 94), (136, 80), (170, 112), (88, 146))]),
    "imagem": lambda d, c: (d.rounded_rectangle((42, 58, 214, 198), radius=20, outline=B, width=14),
                            d.polygon([(60, 184), (110, 116), (146, 162), (168, 136), (200, 184)], fill=B),
                            d.ellipse((150, 84, 182, 116), fill=B)),
    "codigo": lambda d, c: (d.line([(100, 84), (52, 128), (100, 172)], fill=B, width=18, joint="curve"),
                            d.line([(156, 84), (204, 128), (156, 172)], fill=B, width=18, joint="curve"),
                            d.line((142, 66, 114, 190), fill=B, width=14)),
    "fechar": lambda d, c: (d.line((70, 70, 186, 186), fill=B, width=24), d.line((186, 70, 70, 186), fill=B, width=24)),
}

_cache = {}


def renderizar(nome, tam, cor, badge=True, glyph="#FFFFFF"):
    """Retorna imagem PIL RGBA (tam x tam). badge=True: quadrado arredondado colorido com gradiente (estilo iOS);
    badge=False: só o desenho, na cor 'glyph', com fundo transparente."""
    if Image is None or nome not in G:
        return None
    chave = (nome, tam, cor, badge, glyph)
    if chave in _cache:
        return _cache[chave]
    camada = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    G[nome](ImageDraw.Draw(camada), (0, 0, 0, 0))
    if badge:
        base = _rgb(cor_hex(cor))
        topo = tuple(min(255, int(v + (255 - v) * 0.30)) for v in base)
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        grad = Image.new("RGBA", (S, S))
        gd = ImageDraw.Draw(grad)
        for y in range(S):
            t = y / (S - 1)
            gd.line((0, y, S, y), fill=tuple(int(topo[i] * (1 - t) + base[i] * t) for i in range(3)) + (255,))
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.225), fill=255)
        img.paste(grad, (0, 0), mask)
        img = Image.alpha_composite(img, camada)
    else:
        tinta = Image.new("RGBA", (S, S), _rgb(cor_hex(glyph)) + (0,))
        tinta.putalpha(camada.getchannel("A"))
        img = tinta
    img = img.resize((tam, tam), Image.LANCZOS)
    _cache[chave] = img
    return img
