# -*- coding: utf-8 -*-
"""Componentes visuais estilo iOS (desenhados em Canvas)."""
import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

FONTE = "Segoe UI"


# ------------------------------------------------------------------ cores / formas
def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mistura(c1, c2, t):
    a, b = _rgb(c1), _rgb(c2)
    return "#%02X%02X%02X" % tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def clarear(c, t=0.15):
    return mistura(c, "#FFFFFF", t)


def escurecer(c, t=0.15):
    return mistura(c, "#000000", t)


def ret_arred(cv, x1, y1, x2, y2, r, **kw):
    r = max(1, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
           x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


# ------------------------------------------------------------------ botão
class Botao(tk.Canvas):
    """Botão arredondado com ícone, efeito ao passar o mouse e ao clicar."""

    def __init__(self, master, texto="", comando=None, cor="#0A84FF", icone=None, fundo="#1C1C1E",
                 altura=38, tinta=False, largura=None):
        super().__init__(master, height=altura, bg=fundo, highlightthickness=0, bd=0, cursor="hand2")
        self._fonte = tkfont.Font(family=FONTE, size=10, weight="bold")
        self._d = dict(texto=texto, comando=comando, cor=cor, icone=icone, estado="normal", tinta=tinta,
                       fundo=fundo, altura=altura, largura=largura, hover=False, press=False)
        for ev, fn in (("<Enter>", self._entrou), ("<Leave>", self._saiu),
                       ("<ButtonPress-1>", self._apertou), ("<ButtonRelease-1>", self._soltou)):
            self.bind(ev, fn)
        self._desenhar()

    # -- API compatível com ttk.Button
    def configure(self, cnf=None, **kw):
        mapa = {"text": "texto", "command": "comando", "state": "estado", "cor": "cor", "icone": "icone",
                "tinta": "tinta", "fundo": "fundo"}
        for k in list(kw):
            if k in mapa:
                self._d[mapa[k]] = kw.pop(k)
        if kw:
            tk.Canvas.configure(self, **kw)
        self._desenhar()

    config = configure

    # -- eventos
    def _entrou(self, _):
        self._d["hover"] = True
        self._desenhar()

    def _saiu(self, _):
        self._d["hover"] = self._d["press"] = False
        self._desenhar()

    def _apertou(self, _):
        if self._d["estado"] == "normal":
            self._d["press"] = True
            self._desenhar()

    def _soltou(self, ev):
        was = self._d["press"]
        self._d["press"] = False
        self._desenhar()
        dentro = 0 <= ev.x <= self.winfo_width() and 0 <= ev.y <= self.winfo_height()
        if was and dentro and self._d["estado"] == "normal" and self._d["comando"]:
            self._d["comando"]()

    # -- desenho
    def _desenhar(self):
        d = self._d
        ico, texto = d["icone"], d["texto"]
        pad = 16
        larg_ico = (ico.width() + (8 if texto else 0)) if ico else 0
        w = d["largura"] or (pad * 2 + larg_ico + self._fonte.measure(texto))
        h = d["altura"]
        tk.Canvas.configure(self, width=w, bg=d["fundo"])
        self.delete("all")
        cor, normal = d["cor"], d["estado"] == "normal"
        if d["tinta"]:
            fundo = mistura(cor, d["fundo"], 0.82)
            if d["hover"] and normal:
                fundo = mistura(cor, d["fundo"], 0.70)
            if d["press"]:
                fundo = mistura(cor, d["fundo"], 0.55)
            txt = cor
        else:
            fundo = cor
            if d["hover"] and normal:
                fundo = clarear(cor, 0.12)
            if d["press"]:
                fundo = escurecer(cor, 0.18)
            txt = "#FFFFFF"
        if not normal:
            fundo, txt = mistura(cor, d["fundo"], 0.65), mistura(txt, d["fundo"], 0.4)
        dy = 1 if d["press"] else 0
        ret_arred(self, 1, 1 + dy, w - 1, h - 1 + dy, 14, fill=fundo, outline="")
        x = (w - (larg_ico + self._fonte.measure(texto))) / 2
        if ico:
            self.create_image(x, h / 2 + dy, image=ico, anchor="w")
            x += larg_ico
        if texto:
            self.create_text(x, h / 2 + dy, text=texto, anchor="w", fill=txt, font=self._fonte)


class Pilula(tk.Canvas):
    """Etiqueta arredondada (ex.: status de conexão)."""

    def __init__(self, master, texto, cor, fundo, altura=30):
        super().__init__(master, height=altura, bg=fundo, highlightthickness=0, bd=0)
        self._fundo, self._alt = fundo, altura
        self._fonte = tkfont.Font(family=FONTE, size=10, weight="bold")
        self.definir(texto, cor)

    def definir(self, texto, cor):
        w = self._fonte.measure(texto) + 44
        tk.Canvas.configure(self, width=w)
        self.delete("all")
        ret_arred(self, 1, 1, w - 1, self._alt - 1, self._alt / 2, fill=mistura(cor, self._fundo, 0.82), outline="")
        self.create_oval(12, self._alt / 2 - 5, 22, self._alt / 2 + 5, fill=cor, outline="")
        self.create_text(30, self._alt / 2, text=texto, anchor="w", fill=cor, font=self._fonte)


class Segmentado(tk.Frame):
    """Seletor com botões (um selecionado por vez)."""

    def __init__(self, master, opcoes, atual, ao_mudar, fundo, cor_sel, cor_off="#8E8E93"):
        super().__init__(master, bg=fundo)
        self.ao_mudar, self.cor_sel, self.cor_off, self.btns, self.atual = ao_mudar, cor_sel, cor_off, {}, atual
        for valor, texto, icone in opcoes:
            b = Botao(self, texto, lambda v=valor: self._clicou(v), cor_off, icone, fundo, altura=34, tinta=True)
            b.pack(side="left", padx=3)
            self.btns[valor] = b
        self._pintar()

    def _clicou(self, v):
        self.atual = v
        self._pintar()
        self.ao_mudar(v)

    def _pintar(self):
        for v, b in self.btns.items():
            sel = v == self.atual
            b.configure(cor=self.cor_sel if sel else self.cor_off, tinta=not sel)


# ------------------------------------------------------------------ mostradores
class Medidor(tk.Canvas):
    """Mostrador analógico em arco, com ícone, marcações e (opcional) ponteiro."""

    def __init__(self, master, titulo, unidade, vmin, vmax, cores, cor, alerta=None, tam=200, casas=0,
                 icone=None, agulha=False):
        w, h = tam, int(tam * 0.98)
        super().__init__(master, width=w, height=h, bg=cores["painel"], highlightthickness=0)
        self.vmin, self.vmax, self.alerta, self.casas, self.cor, self.agulha = vmin, vmax, alerta, casas, cor, agulha
        self._icone = icone
        ret_arred(self, 2, 2, w - 2, h - 2, tam * 0.11, fill=cores["cartao"], outline=cores["borda"])
        cx, cy, r = w / 2, h * 0.57, tam * 0.335
        self.cx, self.cy, self.r = cx, cy, r
        lw = max(8, int(tam * 0.06))
        box = (cx - r, cy - r, cx + r, cy + r)
        self.create_arc(*box, start=210, extent=-240, style="arc", width=lw, outline=cores["borda"])
        self.arco = self.create_arc(*box, start=210, extent=-0.5, style="arc", width=lw, outline=cor)
        for i in range(11):
            a = math.radians(210 - 240 * i / 10)
            r1, r2 = r + lw * 0.9, r + lw * 0.9 + tam * (0.035 if i % 5 == 0 else 0.02)
            self.create_line(cx + r1 * math.cos(a), cy - r1 * math.sin(a), cx + r2 * math.cos(a), cy - r2 * math.sin(a),
                             fill=cores["sub"], width=2 if i % 5 == 0 else 1)
        x0 = tam * 0.06
        if icone:
            self.create_image(x0, tam * 0.06, image=icone, anchor="nw")
            x0 += icone.width() + 6
        self.create_text(x0, tam * 0.06 + (icone.height() / 2 if icone else tam * 0.05), anchor="w", text=titulo,
                         fill=cores["sub"], font=(FONTE, max(8, int(tam * 0.058)), "bold"))
        self.txt = self.create_text(cx, cy + (r * 0.12 if not agulha else r * 0.50), text="--", fill=cores["texto"],
                                    font=(FONTE, max(11, int(tam * (0.15 if not agulha else 0.12))), "bold"))
        self.create_text(cx, cy + r * (0.52 if not agulha else 0.78), text=unidade, fill=cores["sub"],
                         font=(FONTE, max(8, int(tam * 0.055))))
        for ang, v in ((210, vmin), (-30, vmax)):
            a = math.radians(ang)
            self.create_text(cx + (r * 0.98) * math.cos(a), cy - (r * 0.98) * math.sin(a) + tam * 0.08, text=f"{v:g}",
                             fill=cores["sub"], font=(FONTE, max(7, int(tam * 0.04))))
        if agulha:
            self.ag = self.create_line(cx, cy, cx, cy - r, fill=cor, width=max(3, int(tam * 0.014)), capstyle="round")
            self.create_oval(cx - tam * 0.03, cy - tam * 0.03, cx + tam * 0.03, cy + tam * 0.03, fill=cores["texto"], outline="")

    def set(self, v):
        if v is None:
            self.itemconfig(self.txt, text="--")
            self.itemconfig(self.arco, extent=-0.5, outline=self.cor)
            if self.agulha:
                self._agulha(0)
            return
        frac = min(1, max(0, (v - self.vmin) / ((self.vmax - self.vmin) or 1)))
        cor = "#FF453A" if self.alerta and frac >= self.alerta else self.cor
        self.itemconfig(self.arco, extent=-max(0.5, 240 * frac), outline=cor)
        self.itemconfig(self.txt, text=f"{v:.{self.casas}f}")
        if self.agulha:
            self._agulha(frac)

    def _agulha(self, frac):
        a = math.radians(210 - 240 * frac)
        self.coords(self.ag, self.cx, self.cy, self.cx + self.r * 0.92 * math.cos(a), self.cy - self.r * 0.92 * math.sin(a))


class Cartao(tk.Canvas):
    """Mostrador digital em cartão (estilo widget do iOS) com barra de progresso."""

    def __init__(self, master, titulo, unidade, vmin, vmax, cores, cor, alerta=None, larg=210, alt=118, casas=0,
                 icone=None):
        super().__init__(master, width=larg, height=alt, bg=cores["painel"], highlightthickness=0)
        self.vmin, self.vmax, self.alerta, self.casas, self.cor = vmin, vmax, alerta, casas, cor
        self.larg, self.alt, self.cores = larg, alt, cores
        self._icone = icone
        ret_arred(self, 2, 2, larg - 2, alt - 2, 18, fill=cores["cartao"], outline=cores["borda"])
        x0 = 14
        if icone:
            self.create_image(14, 12, image=icone, anchor="nw")
            x0 = 14 + icone.width() + 8
        self.create_text(x0, 12 + (icone.height() / 2 if icone else 8), anchor="w", text=titulo, fill=cores["sub"],
                         font=(FONTE, max(8, int(alt * 0.085)), "bold"))
        self.txt = self.create_text(14, alt - 26, anchor="sw", text="--", fill=cores["texto"],
                                    font=(FONTE, max(14, int(alt * 0.30)), "bold"))
        self.un = self.create_text(14 + 40, alt - 29, anchor="sw", text=unidade, fill=cores["sub"],
                                   font=(FONTE, max(8, int(alt * 0.085))))
        self.trilho = ret_arred(self, 14, alt - 18, larg - 14, alt - 10, 4, fill=cores["borda"], outline="")
        self.barra = None

    def set(self, v, texto=None):
        if v is None and texto is None:
            self.itemconfig(self.txt, text="--")
            if self.barra:
                self.delete(self.barra)
                self.barra = None
            return
        self.itemconfig(self.txt, text=texto if texto is not None else f"{v:.{self.casas}f}")
        bb = self.bbox(self.txt)
        if bb:
            self.coords(self.un, bb[2] + 6, self.alt - 29)
        if self.barra:
            self.delete(self.barra)
            self.barra = None
        if v is not None:
            frac = min(1, max(0, (v - self.vmin) / ((self.vmax - self.vmin) or 1)))
            cor = "#FF453A" if self.alerta and frac >= self.alerta else self.cor
            x2 = 14 + max(8, (self.larg - 28) * frac)
            self.barra = ret_arred(self, 14, self.alt - 18, x2, self.alt - 10, 4, fill=cor, outline="")


class Grafico(tk.Canvas):
    def __init__(self, master, cores, cor, **kw):
        super().__init__(master, bg=cores["cartao"], highlightthickness=0, **kw)
        self.cores, self.cor = cores, cor

    def desenhar(self, serie, titulo):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        c = self.cores
        self.create_text(12, 12, anchor="nw", text=titulo, fill=c["texto"], font=(FONTE, 10, "bold"))
        if len(serie) < 2 or w < 60:
            self.create_text(w / 2, h / 2, text="Dê duplo clique em um parâmetro\npara ver o gráfico", fill=c["sub"],
                             font=(FONTE, 10), justify="center")
            return
        lo, hi = min(serie), max(serie)
        if hi - lo < 1e-9:
            lo, hi = lo - 1, hi + 1
        pad = (hi - lo) * 0.1
        lo, hi = lo - pad, hi + pad
        x0, y0, x1, y1 = 52, 38, w - 14, h - 22
        for i in range(5):
            y = y0 + (y1 - y0) * i / 4
            self.create_line(x0, y, x1, y, fill=c["borda"])
            self.create_text(x0 - 6, y, anchor="e", text=f"{hi - (hi - lo) * i / 4:.1f}", fill=c["sub"], font=(FONTE, 8))
        n, pts = len(serie), []
        for i, v in enumerate(serie):
            pts += [x0 + (x1 - x0) * i / max(1, n - 1), y1 - (y1 - y0) * (v - lo) / (hi - lo)]
        self.create_line(*pts, fill=self.cor, width=3, smooth=True)


class Rolavel(tk.Frame):
    """Área com rolagem vertical (roda do mouse). Coloque os widgets em .interno"""

    def __init__(self, master, bg):
        super().__init__(master, bg=bg)
        self.cv = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=self.sb.set)
        self.sb.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        self.interno = tk.Frame(self.cv, bg=bg)
        self.janela = self.cv.create_window((0, 0), window=self.interno, anchor="nw")
        self.interno.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfig(self.janela, width=e.width))
        self.cv.bind("<Enter>", lambda e: self.cv.bind_all("<MouseWheel>", self._roda))
        self.cv.bind("<Leave>", lambda e: self.cv.unbind_all("<MouseWheel>"))

    def _roda(self, e):
        self.cv.yview_scroll(int(-e.delta / 120), "units")
