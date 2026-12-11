# -*- coding: utf-8 -*-
"""OBD Studio Brasil - scanner OBD-II para ELM327 (Bluetooth clássico/COM, Bluetooth LE, Wi-Fi, simulador)."""
import base64
import csv
import datetime
import html
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from collections import deque
from tkinter import colorchooser, filedialog, messagebox, ttk

import combustivel
import icones
import vehicles
from ble import BleTransporte, buscar_dispositivos
from dtc import descricao_dtc, sistema_dtc
from elm import ELM327, ELMErro, SerialTransporte, SimTransporte, TcpTransporte, listar_portas
from indicadores import LISTA as INDS, PADRAO as IND_PADRAO, POR_CHAVE
from pids import PIDS
from util import avaliar_formula, ler_json, pasta_app, pasta_usuario, salvar_json, slug
from widgets import FONTE, Botao, Cartao, Grafico, Medidor, Pilula, Rolavel, Segmentado, ret_arred

try:
    from PIL import Image, ImageTk
except Exception:  # Pillow é opcional
    Image = ImageTk = None

NOME = "OBD Studio Brasil"
VERSAO = "1.1.0"
CREDITO = "Desenvolvido por: Dallegrave Tecnologia e Informática - 23 Anos"

TEMAS = {
    "iOS Escuro": dict(bg="#000000", painel="#1C1C1E", cartao="#2C2C2E", texto="#FFFFFF", sub="#8E8E93", borda="#3A3A3C"),
    "iOS Claro": dict(bg="#F2F2F7", painel="#FFFFFF", cartao="#F2F2F7", texto="#000000", sub="#8E8E93", borda="#D1D1D6"),
    "Escuro": dict(bg="#12141A", painel="#1C2029", cartao="#262B36", texto="#E8EAF0", sub="#8A92A6", borda="#2B3140"),
    "Claro": dict(bg="#EEF1F6", painel="#FFFFFF", cartao="#F3F5F9", texto="#1B1F2A", sub="#667085", borda="#D5DBE6"),
    "Grafite": dict(bg="#1B1B1B", painel="#262626", cartao="#303030", texto="#F0F0F0", sub="#9A9A9A", borda="#3E3E3E"),
    "Azul Noite": dict(bg="#0B1220", painel="#131D33", cartao="#1B2842", texto="#E6ECFA", sub="#8FA0C4", borda="#22304F"),
}
ACENTOS = {"Azul": "#0A84FF", "Verde": "#30D158", "Laranja": "#FF9F0A", "Vermelho": "#FF453A",
           "Roxo": "#BF5AF2", "Rosa": "#FF375F", "Ciano": "#64D2FF"}

ESTILOS = ["Clássico", "Esportivo", "Digital", "Minimalista"]
TAMANHOS = ["Pequeno", "Médio", "Grande"]
TAM_GAUGE = {"Pequeno": 150, "Médio": 200, "Grande": 260}
COLS_GAUGE = {"Pequeno": 6, "Médio": 4, "Grande": 3}
TAM_TILE = {"Pequeno": (170, 96), "Médio": (210, 118), "Grande": (260, 146)}
COLS_TILE = {"Pequeno": 6, "Médio": 5, "Grande": 4}

PADRAO = dict(tema="iOS Escuro", acento="#0A84FF", empresa="Minha Oficina", logo="", unid_vel="km/h",
              unid_temp="°C", unid_pres="kPa", intervalo_ms=60, combustivel="Flex (usa sensor de etanol)",
              tipo="Bluetooth / Serial (COM)", ble="", porta="", baud="Auto", host="192.168.0.10",
              porta_tcp="35000", montadora="", modelo="", ano="", motor="", placa="", cliente="",
              estilo_painel="Clássico", tam_painel="Médio", indicadores=list(IND_PADRAO), tanque_l="50")

COMBUSTIVEIS = ["Flex (usa sensor de etanol)", "Gasolina (E30)", "Etanol (E100)", "Diesel"]
TIPOS = ["Bluetooth / Serial (COM)", "Bluetooth LE (Windows 10/11)", "Wi-Fi (TCP)", "Simulador (demonstração)"]

AJUDA = """COMO CONECTAR
1. Ligue a ignição do carro (não precisa dar partida) e plugue o ELM327 na porta OBD-II.
2. Bluetooth CLÁSSICO: pareie no Windows (PIN 1234 ou 0000). Ele cria uma porta COM; no app escolha
   "Bluetooth / Serial (COM)", clique em ↻ e selecione a COM.
3. Bluetooth LE (BLE): escolha "Bluetooth LE (Windows 10/11)", clique em "Buscar adaptadores" e selecione o seu
   (sem parear antes; feche o app do celular, pois o adaptador aceita só uma conexão). Não funciona no Windows 7.
4. Wi-Fi: conecte o PC à rede do adaptador e use "Wi-Fi (TCP)" (padrão 192.168.0.10:35000).
5. Sem adaptador? Use "Simulador" para conhecer todas as telas.

PAINEL
- Escolha o estilo (Clássico, Esportivo, Digital, Minimalista) e o tamanho no topo do Painel.
- Em Configurações você escolhe quais indicadores aparecem.

COMBUSTÍVEL
- Nível: depende do veículo informar (PID 2F). Informe a capacidade do tanque em Configurações para ver litros e autonomia.
- Combustível em uso: usa o percentual de etanol da ECU quando existe; senão estima pela sonda lambda
  (λ) junto com o fluxo de ar e a vazão de combustível. Se o carro não informa esses dados, não é possível identificar.

FALHAS
- Compressão dos cilindros NÃO é lida pela OBD-II. O programa mostra o vácuo do coletor em marcha lenta como
  indicativo (não substitui um teste de compressão).
- Apagar falhas não resolve o problema: se a causa persistir, o código volta.

LOGOMARCAS
- Logo da oficina: Configurações > Escolher logo.
- Logos de montadoras: coloque PNGs na pasta de logos (botão em Configurações) com o nome da montadora em minúsculas,
  ex.: toyota.png, volkswagen.png, mercedes-benz.png.

SEGURANÇA
- Não opere o scanner enquanto dirige; use um observador ou grave os dados em CSV.
"""


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(NOME)
        self.geometry("1240x800")
        self.minsize(1040, 680)
        self.arq_cfg = os.path.join(pasta_usuario(), "config.json")
        self.cfg = dict(PADRAO)
        self.cfg.update(ler_json(self.arq_cfg, {}))
        if self.cfg["tema"] not in TEMAS:
            self.cfg["tema"] = "iOS Escuro"
        self.cfg["indicadores"] = [k for k in self.cfg["indicadores"] if k in POR_CHAVE] or list(IND_PADRAO)
        if self.cfg["estilo_painel"] not in ESTILOS:
            self.cfg["estilo_painel"] = "Clássico"
        if self.cfg["tam_painel"] not in TAMANHOS:
            self.cfg["tam_painel"] = "Médio"
        self.elm = None
        self.rodando = False
        self.suportados = set()
        self.valores, self.hist = {}, {}
        self.sel = set()
        self.params = []
        self.tensao_bat = None
        self.info = {}
        self.fila = queue.Queue()
        self.gravacao = None
        self.grafico_chave = 0x0C
        self.est_hist = deque(maxlen=40)
        self.cons_med = None
        self.aba_atual = "Painel"
        self._cache_ico = {}
        self.itens_painel, self.comb, self.dtc_tiles = {}, {}, {}
        self._ult_mistura = None
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.reconstruir()
        self.after(100, self._tick_fila)
        self.after(250, self._tick_ui)

    # ---------------------------------------------------------- tema / ícones
    @property
    def cores(self):
        return TEMAS.get(self.cfg["tema"], TEMAS["iOS Escuro"])

    def salvar_cfg(self):
        salvar_json(self.arq_cfg, self.cfg)

    def icone(self, nome, tam, cor, badge=True, glyph="#FFFFFF"):
        if ImageTk is None or not icones.disponivel():
            return None
        k = (nome, tam, cor, badge, glyph)
        if k not in self._cache_ico:
            im = icones.renderizar(nome, tam, cor, badge, glyph)
            if im is None:
                return None
            self._cache_ico[k] = ImageTk.PhotoImage(im)
        return self._cache_ico[k]

    def btn(self, pai, texto, cmd, cor="azul", icone=None, tinta=False, fundo=None, altura=38):
        hx = icones.cor_hex(cor)
        img = self.icone(icone, 20, hx, False, hx if tinta else "#FFFFFF") if icone else None
        return Botao(pai, texto, cmd, hx, img, fundo or self.cores["painel"], altura, tinta)

    def aplicar_estilo(self):
        c, ac = self.cores, self.cfg["acento"]
        self.configure(bg=c["bg"])
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=c["bg"], foreground=c["texto"], fieldbackground=c["cartao"],
                    bordercolor=c["borda"], font=(FONTE, 10))
        s.configure("TFrame", background=c["bg"])
        s.configure("Card.TFrame", background=c["painel"])
        s.configure("TLabel", background=c["bg"], foreground=c["texto"])
        s.configure("Card.TLabel", background=c["painel"], foreground=c["texto"])
        s.configure("TNotebook", background=c["bg"], borderwidth=0, tabmargins=(0, 4, 0, 0))
        s.configure("TNotebook.Tab", padding=(14, 9), background=c["bg"], foreground=c["sub"], font=(FONTE, 10, "bold"))
        s.map("TNotebook.Tab", background=[("selected", c["painel"])], foreground=[("selected", ac)])
        s.configure("Treeview", background=c["cartao"], fieldbackground=c["cartao"], foreground=c["texto"],
                    rowheight=30, borderwidth=0)
        s.configure("Treeview.Heading", background=c["painel"], foreground=c["sub"], font=(FONTE, 10, "bold"),
                    borderwidth=0)
        s.map("Treeview", background=[("selected", ac)], foreground=[("selected", "#FFFFFF")])
        s.configure("TCombobox", fieldbackground=c["cartao"], background=c["cartao"], foreground=c["texto"],
                    arrowcolor=c["texto"], padding=4)
        s.map("TCombobox", fieldbackground=[("readonly", c["cartao"])], foreground=[("readonly", c["texto"])])
        s.configure("TEntry", fieldbackground=c["cartao"], foreground=c["texto"], insertcolor=c["texto"], padding=4)
        s.configure("TCheckbutton", background=c["painel"], foreground=c["texto"])
        s.configure("Vertical.TScrollbar", background=c["cartao"], troughcolor=c["painel"], arrowcolor=c["sub"])
        self.option_add("*TCombobox*Listbox.background", c["cartao"])
        self.option_add("*TCombobox*Listbox.foreground", c["texto"])
        self.option_add("*TCombobox*Listbox.selectBackground", ac)

    def carregar_imagem(self, caminho, altura):
        try:
            if Image:
                im = Image.open(caminho).convert("RGBA")
                r = altura / im.height
                im = im.resize((max(1, int(im.width * r)), altura), Image.LANCZOS)
                img = ImageTk.PhotoImage(im)
            else:
                img = tk.PhotoImage(file=caminho)
                f = max(1, img.height() // altura)
                img = img.subsample(f, f)
            self._cache_ico[("logo", caminho, altura)] = img
            return img
        except Exception:
            return None

    def achar_logo_montadora(self, montadora):
        if not montadora:
            return None
        for pasta in (os.path.join(pasta_usuario(), "logos"), os.path.join(pasta_app(), "logos")):
            for ext in (".png", ".gif", ".jpg", ".jpeg"):
                p = os.path.join(pasta, slug(montadora) + ext)
                if os.path.isfile(p):
                    return p
        return None

    def reconstruir(self):
        for w in self.winfo_children():
            w.destroy()
        self.itens_painel, self.comb, self.dtc_tiles = {}, {}, {}
        self._ult_mistura = None
        self.aplicar_estilo()
        self.montar()
        self.recarregar_tabela()
        self.atualizar_status()

    # ---------------------------------------------------------- layout
    def montar(self):
        c, ac = self.cores, self.cfg["acento"]
        topo = tk.Frame(self, bg=c["painel"])
        topo.pack(fill="x")
        inner = tk.Frame(topo, bg=c["painel"])
        inner.pack(fill="x", padx=18, pady=12)
        logo = self.carregar_imagem(self.cfg["logo"], 46) if self.cfg["logo"] and os.path.isfile(self.cfg["logo"]) else None
        logo = logo or self.icone("velocidade", 46, ac)
        if logo:
            tk.Label(inner, image=logo, bg=c["painel"]).pack(side="left", padx=(0, 12))
        tt = tk.Frame(inner, bg=c["painel"])
        tt.pack(side="left")
        tk.Label(tt, text=NOME, bg=c["painel"], fg=c["texto"], font=(FONTE, 19, "bold")).pack(anchor="w")
        tk.Label(tt, text=self.cfg["empresa"], bg=c["painel"], fg=c["sub"], font=(FONTE, 10)).pack(anchor="w")
        dir_ = tk.Frame(inner, bg=c["painel"])
        dir_.pack(side="right")
        lm = self.achar_logo_montadora(self.cfg["montadora"])
        img_m = self.carregar_imagem(lm, 40) if lm else None
        if img_m:
            tk.Label(dir_, image=img_m, bg=c["painel"]).pack(side="right", padx=(14, 0))
        self.pilula = Pilula(dir_, "Desconectado", "#FF453A", c["painel"])
        self.pilula.pack(side="right")

        bar = ttk.Frame(self, padding=(18, 12))
        bar.pack(fill="x")
        self.v_tipo = tk.StringVar(value=self.cfg["tipo"])
        self.v_porta = tk.StringVar(value=self.cfg["porta"])
        self.v_baud = tk.StringVar(value=self.cfg["baud"])
        self.v_host = tk.StringVar(value=self.cfg["host"])
        self.v_ptcp = tk.StringVar(value=self.cfg["porta_tcp"])
        self.v_ble = tk.StringVar(value=self.cfg["ble"])
        cb = ttk.Combobox(bar, textvariable=self.v_tipo, values=TIPOS, state="readonly", width=28)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self._alterna_conexao())
        self.f_serial = ttk.Frame(bar)
        self.cb_porta = ttk.Combobox(self.f_serial, textvariable=self.v_porta, width=38)
        self.cb_porta.pack(side="left", padx=(10, 6))
        self.btn(self.f_serial, "", self.atualizar_portas, "cinza", "atualizar", True, c["bg"], 34).pack(side="left")
        ttk.Label(self.f_serial, text="   Baud:").pack(side="left")
        ttk.Combobox(self.f_serial, textvariable=self.v_baud, values=["Auto", "9600", "38400", "57600", "115200"],
                     width=7, state="readonly").pack(side="left")
        self.f_ble = ttk.Frame(bar)
        self.cb_ble = ttk.Combobox(self.f_ble, textvariable=self.v_ble, width=44)
        self.cb_ble.pack(side="left", padx=(10, 6))
        self.btn_ble = self.btn(self.f_ble, "Buscar adaptadores", self.buscar_ble, "azul", "busca", True, c["bg"], 34)
        self.btn_ble.pack(side="left")
        self.f_tcp = ttk.Frame(bar)
        ttk.Label(self.f_tcp, text="   IP:").pack(side="left")
        ttk.Entry(self.f_tcp, textvariable=self.v_host, width=16).pack(side="left")
        ttk.Label(self.f_tcp, text="   Porta:").pack(side="left")
        ttk.Entry(self.f_tcp, textvariable=self.v_ptcp, width=7).pack(side="left")
        self.btn_conectar = self.btn(bar, "Conectar", self.conectar, "verde", "bluetooth", False, c["bg"], 40)
        self.btn_conectar.pack(side="right")
        self._alterna_conexao()
        self.atualizar_portas()

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=18, pady=(0, 14))
        abas = [("Painel", "velocidade", "azul", self.aba_painel), ("Combustível", "combustivel", "verde", self.aba_comb),
                ("Dados ao vivo", "grafico", "amarelo", self.aba_vivo), ("Falhas", "alerta", "vermelho", self.aba_dtc),
                ("Diagnóstico", "prancheta", "indigo", self.aba_diag), ("Veículo", "carro", "laranja", self.aba_veiculo),
                ("Terminal", "terminal", "roxo", self.aba_terminal),
                ("Configurações", "engrenagem", "cinza", self.aba_config), ("Ajuda", "ajuda", "ciano", self.aba_ajuda),
                ("Desenvolvedor", "info", "cinza", self.aba_dev)]
        self.abas_nomes = [a[0] for a in abas]
        for nome, ic, cor, fn in abas:
            f = ttk.Frame(self.nb, style="Card.TFrame", padding=14)
            kw = {}
            img = self.icone(ic, 16 if nome == "Desenvolvedor" else 22, "#6E6E73" if nome == "Desenvolvedor" else cor)
            if img:
                kw = dict(image=img, compound="left")
            self.nb.add(f, text=" " + nome, **kw)
            fn(f)
        self.nb.bind("<<NotebookTabChanged>>", self._aba_mudou)

    def _aba_mudou(self, _=None):
        try:
            self.aba_atual = self.nb.tab(self.nb.select(), "text").strip()
        except Exception:
            pass

    def idx(self, nome):
        return self.abas_nomes.index(nome)

    def _alterna_conexao(self):
        for fr in (self.f_serial, self.f_tcp, self.f_ble):
            fr.pack_forget()
        t = self.v_tipo.get()
        if t.startswith("Bluetooth LE"):
            self.f_ble.pack(side="left")
        elif t.startswith("Bluetooth"):
            self.f_serial.pack(side="left")
        elif t.startswith("Wi-Fi"):
            self.f_tcp.pack(side="left")

    def atualizar_portas(self):
        portas = listar_portas()
        self.cb_porta["values"] = [f"{d} — {desc}" if desc else d for d, desc in portas]
        if not self.v_porta.get() and portas:
            self.v_porta.set(self.cb_porta["values"][0])

    def buscar_ble(self):
        self.btn_ble.config(state="disabled", text="Buscando...")

        def t():
            try:
                self.fila.put(("ble_lista", buscar_dispositivos(6)))
            except Exception as e:
                self.fila.put(("ble_erro", str(e)))

        threading.Thread(target=t, daemon=True).start()

    # ---------------------------------------------------------- aba Painel
    def tanque(self):
        try:
            return max(1.0, float(str(self.cfg["tanque_l"]).replace(",", ".")))
        except Exception:
            return 50.0

    def _faixa(self, ind):
        un, vmin = self.conv_unidade(ind.un, ind.vmin)
        _, vmax = self.conv_unidade(ind.un, ind.vmax if ind.vmax is not None else self.tanque())
        return un, vmin, vmax

    def _medidor(self, pai, ind, tam, agulha=False):
        c = self.cores
        un, vmin, vmax = self._faixa(ind)
        m = Medidor(pai, ind.titulo, un, vmin, vmax, c, icones.cor_hex(ind.cor), ind.alerta, tam, ind.casas,
                    self.icone(ind.icone, max(18, int(tam * 0.12)), ind.cor), agulha)
        return m

    def _cartao(self, pai, ind, larg, alt):
        un, vmin, vmax = self._faixa(ind)
        return Cartao(pai, ind.titulo, un, vmin, vmax, self.cores, icones.cor_hex(ind.cor), ind.alerta, larg, alt,
                      ind.casas, self.icone(ind.icone, max(18, int(alt * 0.24)), ind.cor))

    def aba_painel(self, f):
        c, ac = self.cores, self.cfg["acento"]
        bar = tk.Frame(f, bg=c["painel"])
        bar.pack(fill="x", pady=(0, 10))
        tk.Label(bar, text="Estilo", bg=c["painel"], fg=c["sub"], font=(FONTE, 9, "bold")).pack(side="left", padx=(0, 6))
        Segmentado(bar, [(e, e, None) for e in ESTILOS], self.cfg["estilo_painel"], self._mudar_estilo,
                   c["painel"], ac).pack(side="left")
        tk.Label(bar, text="    Tamanho", bg=c["painel"], fg=c["sub"], font=(FONTE, 9, "bold")).pack(side="left", padx=(0, 6))
        Segmentado(bar, [(t, t, None) for t in TAMANHOS], self.cfg["tam_painel"], self._mudar_tamanho,
                   c["painel"], ac).pack(side="left")
        self.area_painel = Rolavel(f, c["painel"])
        self.area_painel.pack(fill="both", expand=True)
        self.lbl_info = tk.Label(f, text="", bg=c["painel"], fg=c["sub"], anchor="w", font=(FONTE, 9))
        self.lbl_info.pack(fill="x", pady=(6, 0))
        self.montar_painel()

    def _mudar_estilo(self, v):
        self.cfg["estilo_painel"] = v
        self.salvar_cfg()
        self.montar_painel()

    def _mudar_tamanho(self, v):
        self.cfg["tam_painel"] = v
        self.salvar_cfg()
        self.montar_painel()

    def montar_painel(self):
        c = self.cores
        host = self.area_painel.interno
        for w in host.winfo_children():
            w.destroy()
        self.itens_painel = {}
        estilo, tam = self.cfg["estilo_painel"], self.cfg["tam_painel"]
        base = TAM_GAUGE[tam]
        inds = [POR_CHAVE[k] for k in self.cfg["indicadores"] if k in POR_CHAVE]

        def grade(pai, itens, colunas, cria):
            for i, ind in enumerate(itens):
                w = cria(pai, ind)
                w.grid(row=i // colunas, column=i % colunas, padx=8, pady=8)
                self.itens_painel[ind.chave] = w
            for k in range(colunas):
                pai.columnconfigure(k, weight=1)

        if estilo == "Clássico":
            grade(host, inds, COLS_GAUGE[tam], lambda p, i: self._medidor(p, i, base))
        elif estilo == "Digital":
            lg, al = TAM_TILE[tam]
            grade(host, inds, COLS_TILE[tam], lambda p, i: self._cartao(p, i, lg, al))
        else:
            gigante = min(440, int(base * (1.45 if estilo == "Esportivo" else 1.8)))
            topo = tk.Frame(host, bg=c["painel"])
            topo.pack(pady=6)
            for ch in ("rpm", "vel"):
                m = self._medidor(topo, POR_CHAVE[ch], gigante, True)
                m.pack(side="left", padx=12)
                self.itens_painel[ch] = m
            resto = [i for i in inds if i.chave not in ("rpm", "vel")]
            g = tk.Frame(host, bg=c["painel"])
            g.pack(pady=6)
            if estilo == "Esportivo":
                peq = max(120, int(base * 0.72))
                for n, ind in enumerate(resto):
                    m = self._medidor(g, ind, peq)
                    m.grid(row=n // 6, column=n % 6, padx=6, pady=6)
                    self.itens_painel[ind.chave] = m
            else:
                lg, al = TAM_TILE["Pequeno"]
                for n, ind in enumerate(resto[:4] or [POR_CHAVE[k] for k in ("temp", "nivel", "tensao", "cons")]):
                    w = self._cartao(g, ind, lg, al)
                    w.grid(row=0, column=n, padx=6, pady=6)
                    self.itens_painel[ind.chave] = w

    # ---------------------------------------------------------- aba Combustível
    def aba_comb(self, f):
        c = self.cores
        area = Rolavel(f, c["painel"])
        area.pack(fill="both", expand=True)
        h = area.interno
        l1 = tk.Frame(h, bg=c["painel"])
        l1.pack(pady=6)
        self.comb["nivel"] = self._medidor(l1, POR_CHAVE["nivel"], 220)
        self.comb["nivel"].pack(side="left", padx=8)
        self.comb["etanol"] = self._medidor(l1, POR_CHAVE["etanol"], 220)
        self.comb["etanol"].pack(side="left", padx=8)
        card = tk.Canvas(l1, width=430, height=216, bg=c["painel"], highlightthickness=0)
        ret_arred(card, 2, 2, 428, 214, 24, fill=c["cartao"], outline=c["borda"])
        img = self.icone("gota", 30, "verde")
        if img:
            card.create_image(18, 16, image=img, anchor="nw")
        card.create_text(58, 31, anchor="w", text="COMBUSTÍVEL EM USO", fill=c["sub"], font=(FONTE, 10, "bold"))
        self.comb_tipo = card.create_text(20, 78, anchor="w", text="—", fill=c["texto"], font=(FONTE, 19, "bold"), width=390)
        self.comb_conf = card.create_text(20, 118, anchor="w", text="", fill=self.cfg["acento"], font=(FONTE, 10, "bold"))
        self.comb_fonte = card.create_text(20, 162, anchor="w", text="", fill=c["sub"], font=(FONTE, 9), width=390)
        self.comb_card = card
        card.pack(side="left", padx=8)
        l2 = tk.Frame(h, bg=c["painel"])
        l2.pack(pady=6)
        lg, al = TAM_TILE["Médio"]
        for i, ch in enumerate(("litros", "autonomia", "cons", "lambda", "sonda", "stft", "ltft")):
            t = self._cartao(l2, POR_CHAVE[ch], lg, al)
            t.grid(row=i // 4, column=i % 4, padx=8, pady=8)
            self.comb[ch] = t
        self.comb_mistura = Pilula(h, "Sem leitura da sonda", "#8E8E93", c["painel"], 34)
        self.comb_mistura.pack(pady=(4, 2))
        self.lbl_comb_nota = tk.Label(h, text="", bg=c["painel"], fg=c["sub"], font=(FONTE, 9), wraplength=900, justify="center")
        self.lbl_comb_nota.pack(pady=6)

    # ---------------------------------------------------------- aba Dados ao vivo
    def aba_vivo(self, f):
        c, ac = self.cores, self.cfg["acento"]
        bt = tk.Frame(f, bg=c["painel"])
        bt.pack(fill="x", pady=(0, 10))
        self.btn(bt, "Marcar todos", lambda: self.marcar(True), "azul", "check", True).pack(side="left")
        self.btn(bt, "Desmarcar", lambda: self.marcar(False), "cinza", "fechar", True).pack(side="left", padx=8)
        self.btn_rec = self.btn(bt, "Gravar CSV", self.alternar_gravacao, "vermelho", "rec")
        self.btn_rec.pack(side="left")
        corpo = tk.Frame(f, bg=c["painel"])
        corpo.pack(fill="both", expand=True)
        cols = ("uso", "pid", "nome", "valor", "un")
        self.tree = ttk.Treeview(corpo, columns=cols, show="headings", selectmode="browse")
        for col, tx, w in (("uso", "Ler", 46), ("pid", "PID", 56), ("nome", "Parâmetro", 290),
                           ("valor", "Valor", 110), ("un", "Un.", 60)):
            self.tree.heading(col, text=tx)
            self.tree.column(col, width=w, anchor="w" if col == "nome" else "center")
        sb = ttk.Scrollbar(corpo, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.tree.bind("<Button-1>", self._clique_tabela)
        self.tree.bind("<Double-1>", self._duplo_tabela)
        self.grafico = Grafico(corpo, c, ac, width=430)
        self.grafico.pack(side="left", fill="both", padx=(12, 0))

    # ---------------------------------------------------------- aba Falhas
    def aba_dtc(self, f):
        c = self.cores
        st = tk.Frame(f, bg=c["painel"])
        st.pack(fill="x", pady=(0, 8))
        self.ico_ok, self.ico_falha = self.icone("check", 46, "verde"), self.icone("alerta", 46, "vermelho")
        self.ico_nd = self.icone("info", 46, "cinza")
        self.lbl_dtc_ico = tk.Label(st, bg=c["painel"])
        if self.ico_nd:
            self.lbl_dtc_ico.configure(image=self.ico_nd)
        self.lbl_dtc_ico.pack(side="left", padx=(0, 12))
        self.lbl_dtc = tk.Label(st, text="Nenhuma leitura ainda. Use os botões ao lado.", bg=c["painel"], fg=c["texto"],
                                font=(FONTE, 14, "bold"), anchor="w")
        self.lbl_dtc.pack(side="left")
        bt = tk.Frame(f, bg=c["painel"])
        bt.pack(fill="x", pady=(0, 10))
        self.btn(bt, "Confirmadas", lambda: self.ler_dtcs(0x03), "azul", "check", altura=44).pack(side="left")
        self.btn(bt, "Pendentes", lambda: self.ler_dtcs(0x07), "laranja", "alerta", altura=44).pack(side="left", padx=8)
        self.btn(bt, "Permanentes", lambda: self.ler_dtcs(0x0A), "roxo", "alerta", altura=44).pack(side="left")
        self.btn(bt, "Apagar falhas", self.apagar_dtcs, "vermelho", "lixo", altura=44).pack(side="left", padx=8)
        self.btn(bt, "Pesquisar código", self.pesquisar_dtc, "cinza", "busca", True, altura=44).pack(side="right")
        tl = tk.Frame(f, bg=c["painel"])
        tl.pack(fill="x", pady=(0, 6))
        for ch in ("ambiente", "map", "vacuo", "turbo", "temp", "tensao"):
            t = self._cartao(tl, POR_CHAVE[ch], 176, 92)
            t.pack(side="left", padx=(0, 8))
            self.dtc_tiles[ch] = t
        self.lbl_comp = tk.Label(f, text="Análise de pressão de admissão: aguardando dados.", bg=c["painel"], fg=c["sub"],
                                 font=(FONTE, 10, "bold"), anchor="w", wraplength=1050, justify="left")
        self.lbl_comp.pack(fill="x")
        tk.Label(f, text="A compressão dos cilindros não é medida pela OBD-II. O vácuo do coletor em marcha lenta é apenas "
                         "um indicativo; para um diagnóstico confiável faça o teste de compressão com manômetro.",
                 bg=c["painel"], fg=c["sub"], font=(FONTE, 8), anchor="w", wraplength=1050, justify="left").pack(fill="x", pady=(0, 6))
        self.tree_dtc = ttk.Treeview(f, columns=("cod", "tipo", "sis", "desc"), show="headings")
        for col, tx, w in (("cod", "Código", 90), ("tipo", "Tipo", 110), ("sis", "Sistema", 160), ("desc", "Descrição", 640)):
            self.tree_dtc.heading(col, text=tx)
            self.tree_dtc.column(col, width=w, anchor="w")
        self.tree_dtc.tag_configure("Confirmado", foreground="#FF453A")
        self.tree_dtc.tag_configure("Pendente", foreground="#FF9F0A")
        self.tree_dtc.tag_configure("Permanente", foreground="#BF5AF2")
        self.tree_dtc.pack(fill="both", expand=True)

    # ---------------------------------------------------------- aba Diagnóstico
    def aba_diag(self, f):
        c = self.cores
        bt = tk.Frame(f, bg=c["painel"])
        bt.pack(fill="x", pady=(0, 10))
        self.btn(bt, "Ler diagnóstico completo", self.diag_completo, "azul", "prancheta", altura=44).pack(side="left")
        self.btn(bt, "Gerar relatório HTML", self.gerar_relatorio, "verde", "salvar", altura=44).pack(side="left", padx=8)
        self.lbl_diag = tk.Label(f, text="Clique em \"Ler diagnóstico completo\".", bg=c["painel"], fg=c["texto"],
                                 justify="left", anchor="w", font=(FONTE, 10))
        self.lbl_diag.pack(fill="x", pady=(0, 8))
        self.tree_pront = ttk.Treeview(f, columns=("m", "e"), show="headings", height=11)
        self.tree_pront.heading("m", text="Monitor de prontidão")
        self.tree_pront.heading("e", text="Estado")
        self.tree_pront.column("m", width=300)
        self.tree_pront.column("e", width=130, anchor="center")
        self.tree_pront.tag_configure("Pronto", foreground="#30D158")
        self.tree_pront.tag_configure("Incompleto", foreground="#FF9F0A")
        self.tree_pront.tag_configure("N/A", foreground=c["sub"])
        self.tree_pront.pack(side="left", fill="y")
        self.txt_quadro = tk.Text(f, width=50, height=12, bg=c["cartao"], fg=c["texto"], relief="flat",
                                  font=(FONTE, 10), highlightthickness=0, padx=12, pady=10)
        self.txt_quadro.pack(side="left", fill="both", expand=True, padx=(12, 0))

    # ---------------------------------------------------------- aba Veículo
    def aba_veiculo(self, f):
        c = self.cores
        self.v = {k: tk.StringVar(value=self.cfg[k]) for k in ("montadora", "modelo", "ano", "motor", "placa", "cliente")}
        self.v["combustivel"] = tk.StringVar(value=self.cfg["combustivel"])
        g = tk.Frame(f, bg=c["painel"])
        g.pack(fill="x")
        campos = [("Montadora", "montadora"), ("Modelo", "modelo"), ("Ano", "ano"), ("Motor/versão", "motor"),
                  ("Placa", "placa"), ("Cliente/proprietário", "cliente"), ("Combustível (consumo)", "combustivel")]
        for i, (tx, k) in enumerate(campos):
            tk.Label(g, text=tx, bg=c["painel"], fg=c["texto"], font=(FONTE, 10)).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 14))
            if k == "montadora":
                w = ttk.Combobox(g, textvariable=self.v[k], values=vehicles.montadoras(), width=34)
                w.bind("<<ComboboxSelected>>", lambda e: self._troca_montadora())
            elif k == "modelo":
                self.cb_modelo = w = ttk.Combobox(g, textvariable=self.v[k], values=vehicles.modelos(self.cfg["montadora"]), width=34)
            elif k == "ano":
                w = ttk.Combobox(g, textvariable=self.v[k], values=[str(a) for a in range(datetime.date.today().year + 1, 1995, -1)], width=34)
            elif k == "combustivel":
                w = ttk.Combobox(g, textvariable=self.v[k], values=COMBUSTIVEIS, state="readonly", width=34)
            else:
                w = ttk.Entry(g, textvariable=self.v[k], width=36)
            w.grid(row=i, column=1, sticky="w", pady=4)
        bt = tk.Frame(f, bg=c["painel"])
        bt.pack(fill="x", pady=12)
        self.btn(bt, "Salvar veículo", self.salvar_veiculo, "verde", "check", altura=42).pack(side="left")
        self.btn(bt, "Importar parâmetros / catálogo", self.importar_params, "azul", "pasta", altura=42).pack(side="left", padx=8)
        self.btn(bt, "Exportar modelo CSV", self.exportar_modelo, "cinza", "salvar", True, altura=42).pack(side="left")
        tk.Label(f, text="Parâmetros específicos do fabricante aplicáveis a este veículo:", bg=c["painel"], fg=c["sub"],
                 font=(FONTE, 10, "bold")).pack(anchor="w")
        self.tree_par = ttk.Treeview(f, columns=("nome", "hdr", "cmd", "un"), show="headings", height=6)
        for col, tx, w in (("nome", "Nome", 320), ("hdr", "Header", 80), ("cmd", "Comando", 100), ("un", "Un.", 60)):
            self.tree_par.heading(col, text=tx)
            self.tree_par.column(col, width=w)
        self.tree_par.pack(fill="both", expand=True)
        self.recarregar_params_tree()

    def aba_terminal(self, f):
        c = self.cores
        self.term = tk.Text(f, bg=c["bg"], fg="#30D158", relief="flat", font=("Consolas", 10), state="disabled",
                            insertbackground=c["texto"], padx=10, pady=8)
        self.term.pack(fill="both", expand=True)
        linha = tk.Frame(f, bg=c["painel"])
        linha.pack(fill="x", pady=(10, 0))
        self.v_term = tk.StringVar()
        e = ttk.Entry(linha, textvariable=self.v_term)
        e.pack(side="left", fill="x", expand=True, ipady=4)
        e.bind("<Return>", lambda ev: self.enviar_terminal())
        self.btn(linha, "Enviar", self.enviar_terminal, "azul", "enviar").pack(side="left", padx=8)

    # ---------------------------------------------------------- aba Configurações
    def aba_config(self, f):
        c = self.cores
        self.vc = {"tema": tk.StringVar(value=self.cfg["tema"]), "empresa": tk.StringVar(value=self.cfg["empresa"]),
                   "unid_vel": tk.StringVar(value=self.cfg["unid_vel"]), "unid_temp": tk.StringVar(value=self.cfg["unid_temp"]),
                   "unid_pres": tk.StringVar(value=self.cfg["unid_pres"]),
                   "intervalo_ms": tk.StringVar(value=str(self.cfg["intervalo_ms"])),
                   "estilo_painel": tk.StringVar(value=self.cfg["estilo_painel"]),
                   "tam_painel": tk.StringVar(value=self.cfg["tam_painel"]),
                   "tanque_l": tk.StringVar(value=str(self.cfg["tanque_l"]))}
        esq = tk.Frame(f, bg=c["painel"])
        esq.pack(side="left", anchor="n", padx=(0, 30))
        linhas = [("Tema", "tema", list(TEMAS)), ("Nome da empresa/oficina", "empresa", None),
                  ("Estilo do painel", "estilo_painel", ESTILOS), ("Tamanho dos mostradores", "tam_painel", TAMANHOS),
                  ("Velocidade", "unid_vel", ["km/h", "mph"]), ("Temperatura", "unid_temp", ["°C", "°F"]),
                  ("Pressão", "unid_pres", ["kPa", "bar", "psi"]), ("Capacidade do tanque (L)", "tanque_l", None),
                  ("Pausa entre leituras (ms)", "intervalo_ms", None)]
        for i, (tx, k, vals) in enumerate(linhas):
            tk.Label(esq, text=tx, bg=c["painel"], fg=c["texto"], font=(FONTE, 10)).grid(row=i, column=0, sticky="w", pady=5, padx=(0, 14))
            w = ttk.Combobox(esq, textvariable=self.vc[k], values=vals, state="readonly", width=24) if vals else ttk.Entry(esq, textvariable=self.vc[k], width=26)
            w.grid(row=i, column=1, sticky="w")
        r = len(linhas)
        tk.Label(esq, text="Cor de destaque", bg=c["painel"], fg=c["texto"], font=(FONTE, 10)).grid(row=r, column=0, sticky="w", pady=8)
        fa = tk.Frame(esq, bg=c["painel"])
        fa.grid(row=r, column=1, sticky="w")
        for nome, hx in ACENTOS.items():
            tk.Button(fa, bg=hx, activebackground=hx, width=2, relief="flat", bd=0, cursor="hand2",
                      command=lambda h=hx: self._set_acento(h)).pack(side="left", padx=3)
        self.btn(fa, "Outra...", self._escolher_cor, "cinza", "paleta", True, altura=30).pack(side="left", padx=6)
        bt = tk.Frame(esq, bg=c["painel"])
        bt.grid(row=r + 1, column=0, columnspan=2, sticky="w", pady=12)
        self.btn(bt, "Logo da empresa", self.escolher_logo, "azul", "imagem", True).pack(side="left")
        self.btn(bt, "Remover", self.remover_logo, "cinza", "fechar", True).pack(side="left", padx=6)
        self.btn(bt, "Pasta de logos", self.abrir_pasta_logos, "laranja", "pasta", True).pack(side="left")
        self.btn(esq, "Aplicar e salvar", self.aplicar_config, "verde", "check", altura=44).grid(row=r + 2, column=0, columnspan=2, sticky="w")
        dir_ = tk.Frame(f, bg=c["painel"])
        dir_.pack(side="left", anchor="n")
        tk.Label(dir_, text="Indicadores exibidos no Painel", bg=c["painel"], fg=c["sub"], font=(FONTE, 10, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.v_ind = {}
        for i, ind in enumerate(INDS):
            v = tk.BooleanVar(value=ind.chave in self.cfg["indicadores"])
            self.v_ind[ind.chave] = v
            ttk.Checkbutton(dir_, text=ind.titulo, variable=v).grid(row=1 + i // 2, column=i % 2, sticky="w", padx=(0, 24), pady=2)

    def aba_ajuda(self, f):
        c = self.cores
        t = tk.Text(f, bg=c["cartao"], fg=c["texto"], relief="flat", font=(FONTE, 10), wrap="word", padx=14, pady=10,
                    highlightthickness=0)
        t.insert("1.0", AJUDA)
        t.configure(state="disabled")
        t.pack(fill="both", expand=True)

    def aba_dev(self, f):
        c = self.cores
        box = tk.Frame(f, bg=c["painel"])
        box.place(relx=0.5, rely=0.42, anchor="center")
        tk.Label(box, text=CREDITO, bg=c["painel"], fg=c["sub"], font=(FONTE, 11)).pack()
        tk.Label(box, text=f"{NOME} • versão {VERSAO}", bg=c["painel"], fg=c["sub"], font=(FONTE, 9)).pack(pady=(6, 0))

    # ---------------------------------------------------------- unidades / valores
    def conv_unidade(self, un, v):
        if un == "km/h" and self.cfg["unid_vel"] == "mph":
            return "mph", v * 0.621371
        if un == "°C" and self.cfg["unid_temp"] == "°F":
            return "°F", v * 9 / 5 + 32
        if un == "kPa" and self.cfg["unid_pres"] == "bar":
            return "bar", v / 100
        if un == "kPa" and self.cfg["unid_pres"] == "psi":
            return "psi", v * 0.145038
        return un, v

    def fmt(self, chave, v):
        if v is None:
            return "—"
        if isinstance(chave, int):
            p = PIDS[chave]
            if p.fmt:
                return p.fmt(v)
            v = self.conv_unidade(p.unidade, v)[1]
        return f"{v:.0f}" if float(v).is_integer() or abs(v) >= 100 else f"{v:.2f}"

    def un_chave(self, chave):
        if isinstance(chave, int):
            return self.conv_unidade(PIDS[chave].unidade, 0)[0]
        return self.params[int(chave[1:])].get("unidade", "")

    def nome_chave(self, chave):
        return PIDS[chave].nome if isinstance(chave, int) else self.params[int(chave[1:])]["nome"]

    def valor_ind(self, ch):
        v, ind = self.valores, POR_CHAVE[ch]
        if ch == "tensao":
            x = v.get(0x42)
            return x if x is not None else self.tensao_bat
        if ind.pid is not None:
            return v.get(ind.pid)
        if ch == "cons":
            return self.consumo_kml()
        if ch == "litros":
            n = v.get(0x2F)
            return None if n is None else n * self.tanque() / 100
        if ch == "autonomia":
            lit = self.valor_ind("litros")
            return None if (lit is None or not self.cons_med) else lit * self.cons_med
        if ch == "lambda":
            return combustivel.lambda_medido(v)
        mp = v.get(0x0B)
        if ch in ("vacuo", "turbo") and mp is not None:
            dif = (v.get(0x33) or 101) - mp
            return dif if ch == "vacuo" else max(0, -dif) if -dif > 3 else 0
        return None

    def set_obj(self, obj, ch, valor="__auto__"):
        val = self.valor_ind(ch) if valor == "__auto__" else valor
        if val is not None:
            val = self.conv_unidade(POR_CHAVE[ch].un, val)[1]
        obj.set(val)

    def consumo_kml(self):
        v = self.valores
        maf, vel = v.get(0x10), v.get(0x0D)
        if maf is None or vel is None or vel < 2 or maf <= 0:
            return None
        comb = self.cfg["combustivel"]
        if comb.startswith("Diesel"):
            afr, dens = 14.5, 0.835
        else:
            if comb.startswith("Flex"):
                if v.get(0x52) is not None:
                    e = v[0x52] / 100
                elif len(self.est_hist) >= 8:
                    e = sorted(self.est_hist)[len(self.est_hist) // 2]
                else:
                    e = 0.30
            else:
                e = 1.0 if comb.startswith("Etanol") else 0.30
            afr, dens = combustivel.afr_estequiometrico(e), combustivel.densidade(e)
        lph = maf / afr / (dens * 1000) * 3600
        return vel / lph if lph > 0 else None

    # ---------------------------------------------------------- conexão
    def conectar(self):
        if self.elm:
            return self.desconectar()
        tipo = self.v_tipo.get()
        self.cfg.update(tipo=tipo, porta=self.v_porta.get(), baud=self.v_baud.get(), host=self.v_host.get(),
                        porta_tcp=self.v_ptcp.get(), ble=self.v_ble.get())
        self.salvar_cfg()
        self.pilula.definir("Conectando...", "#FF9F0A")
        self.btn_conectar.config(state="disabled")
        cfg = dict(self.cfg)

        def tarefa():
            try:
                if tipo.startswith("Simulador"):
                    tentativas = [SimTransporte()]
                elif tipo.startswith("Wi-Fi"):
                    tentativas = [TcpTransporte(cfg["host"], cfg["porta_tcp"])]
                elif tipo.startswith("Bluetooth LE"):
                    end = cfg["ble"].split(" — ")[-1].strip()
                    if not end:
                        raise ELMErro("Clique em \"Buscar adaptadores\" e escolha o seu adaptador na lista.")
                    tentativas = [BleTransporte(end)]
                else:
                    porta = cfg["porta"].split(" ")[0].strip()
                    if not porta:
                        raise ELMErro("Escolha a porta COM do adaptador (pareie o Bluetooth primeiro).")
                    bauds = [38400, 115200, 9600, 57600] if cfg["baud"] == "Auto" else [int(cfg["baud"])]
                    tentativas = [SerialTransporte(porta, b) for b in bauds]
                ultimo = None
                for t in tentativas:
                    elm = ELM327(t)
                    try:
                        elm.conectar()
                        break
                    except Exception as e:
                        ultimo = e
                        elm.fechar()
                else:
                    raise ultimo
                sup = elm.pids_suportados()
                info = dict(versao=elm.versao, protocolo=elm.protocolo)
                pr = elm.prontidao()
                info["mil"], info["n_dtc"] = (pr[0], pr[1]) if pr else (False, 0)
                self.fila.put(("conectado", elm, sup, info))
            except Exception as e:
                self.fila.put(("erro_conexao", str(e)))

        threading.Thread(target=tarefa, daemon=True).start()

    def desconectar(self, msg=None):
        self.rodando = False
        self.parar_gravacao()
        elm, self.elm = self.elm, None
        if elm:
            threading.Thread(target=elm.fechar, daemon=True).start()
        self.suportados = set()
        self.atualizar_status()
        self.recarregar_tabela()
        if msg:
            messagebox.showwarning(NOME, msg)

    def atualizar_status(self):
        if self.elm:
            self.pilula.definir("Conectado — " + (self.info.get("protocolo") or "OBD-II"), "#30D158")
            self.btn_conectar.config(text="Desconectar", cor="#FF453A", state="normal")
        else:
            self.pilula.definir("Desconectado", "#FF453A")
            self.btn_conectar.config(text="Conectar", cor="#30D158", state="normal")

    # ---------------------------------------------------------- polling
    def _pids_aba(self):
        a = self.aba_atual
        if a == "Painel":
            base = set()
            for ch in self.cfg["indicadores"]:
                base |= set(POR_CHAVE[ch].pids)
            if self.cfg["estilo_painel"] in ("Esportivo", "Minimalista"):
                base |= {0x0C, 0x0D}
            return base
        if a == "Combustível":
            return {0x2F, 0x52, 0x51, 0x10, 0x5E, 0x24, 0x34, 0x44, 0x14, 0x06, 0x07, 0x0D, 0x0C}
        if a == "Falhas":
            return {0x46, 0x0B, 0x33, 0x05, 0x42, 0x0C, 0x0D}
        return set()

    def _chaves_ativas(self):
        chaves = {p for p in self._pids_aba() if p in self.suportados}
        chaves |= {k for k in self.sel if not isinstance(k, int) or k in self.suportados}
        ints = sorted(k for k in chaves if isinstance(k, int))
        return ints + sorted(k for k in chaves if not isinstance(k, int))

    def _ler_chave(self, elm, ch):
        if isinstance(ch, int):
            d = elm.query(1, ch)
            return PIDS[ch].fn(d) if d is not None and len(d) >= PIDS[ch].n else None
        p = self.params[int(ch[1:])]
        d = elm.consulta_bruta(p["header"], p["comando"])
        return avaliar_formula(p["formula"] or "A", d) if d else None

    def _loop(self, elm):
        falhas, ult_v = 0, 0
        while self.rodando and self.elm is elm:
            chaves = self._chaves_ativas()
            if not chaves:
                time.sleep(0.2)
            for ch in chaves:
                if not self.rodando or self.elm is not elm:
                    return
                try:
                    val = self._ler_chave(elm, ch)
                    falhas = 0
                except Exception as e:
                    falhas += 1
                    if falhas >= 6:
                        self.fila.put(("desconectado", f"Conexão perdida: {e}"))
                        return
                    time.sleep(0.2)
                    continue
                if val is not None:
                    self.valores[ch] = val
                    self.hist.setdefault(ch, deque(maxlen=300)).append(val)
            if 0x42 not in self.suportados and time.time() - ult_v > 5 and (self.aba_atual in ("Painel", "Falhas")):
                try:
                    self.tensao_bat = elm.tensao()
                except Exception:
                    pass
                ult_v = time.time()
            self._gravar_linha()
            time.sleep(max(0, float(self.cfg["intervalo_ms"])) / 1000)

    # ---------------------------------------------------------- jobs (ações pontuais)
    def _job(self, func, ok):
        if not self.elm:
            messagebox.showinfo(NOME, "Conecte-se ao adaptador primeiro (ou use o Simulador).")
            return
        elm = self.elm

        def t():
            try:
                with elm.lock:
                    r = func(elm)
                self.fila.put(("job", ok, r))
            except Exception as e:
                self.fila.put(("job_erro", str(e)))

        threading.Thread(target=t, daemon=True).start()

    TIPOS_DTC = {0x03: "Confirmado", 0x07: "Pendente", 0x0A: "Permanente"}

    def ler_dtcs(self, modo):
        self._job(lambda e: e.ler_dtcs(modo), lambda r: self._mostrar_dtcs(r, modo))

    def _mostrar_dtcs(self, codigos, modo):
        tipo = self.TIPOS_DTC[modo]
        self.tree_dtc.delete(*self.tree_dtc.get_children())
        for cod in codigos:
            self.tree_dtc.insert("", "end", values=(cod, tipo, sistema_dtc(cod), descricao_dtc(cod)), tags=(tipo,))
        if codigos:
            self.lbl_dtc.config(text=f"{len(codigos)} falha(s) {tipo.lower()}(s) encontrada(s)", fg="#FF453A")
            if self.ico_falha:
                self.lbl_dtc_ico.config(image=self.ico_falha)
        else:
            self.lbl_dtc.config(text=f"Nenhuma falha {tipo.lower()} encontrada", fg="#30D158")
            if self.ico_ok:
                self.lbl_dtc_ico.config(image=self.ico_ok)

    def apagar_dtcs(self):
        if not messagebox.askyesno(NOME, "Apagar as falhas também apaga dados de congelamento e reinicia os monitores "
                                   "de emissões. Se a causa continuar, o código voltará.\n\nDeseja continuar?"):
            return
        self._job(lambda e: e.limpar_dtcs(), lambda ok: messagebox.showinfo(
            NOME, "Comando enviado com sucesso." if ok else "A ECU não confirmou. Ligue a ignição (motor desligado) e tente de novo."))

    def pesquisar_dtc(self):
        sel = self.tree_dtc.selection()
        if not sel:
            return messagebox.showinfo(NOME, "Selecione um código na lista.")
        cod = self.tree_dtc.item(sel[0], "values")[0]
        q = f"{cod} {self.cfg['montadora']} {self.cfg['modelo']} {self.cfg['ano']} significado".replace(" ", "+")
        webbrowser.open("https://www.google.com/search?q=" + q)

    def diag_completo(self):
        def coleta(e):
            return dict(vin=e.vin(), tensao=e.tensao(), protocolo=e.protocolo, versao=e.versao, pront=e.prontidao(),
                        dtc={m: e.ler_dtcs(m) for m in (0x03, 0x07, 0x0A)}, quadro=e.quadro_congelado())
        self._job(coleta, self._mostrar_diag)

    def _mostrar_diag(self, d):
        self.diag = d
        mil = d["pront"][0] if d["pront"] else None
        self.lbl_diag.config(text=f"VIN: {d['vin'] or 'não disponível'}\nTensão da bateria: "
                             f"{d['tensao'] if d['tensao'] is not None else '—'} V\nProtocolo: {d['protocolo']}   |   Adaptador: {d['versao']}\n"
                             f"Luz MIL: {'ACESA' if mil else 'apagada' if mil is not None else '—'}   |   Falhas: "
                             f"{len(d['dtc'][3])} confirmadas, {len(d['dtc'][7])} pendentes, {len(d['dtc'][10])} permanentes")
        self.tree_pront.delete(*self.tree_pront.get_children())
        for m, e in (d["pront"][2] if d["pront"] else []):
            self.tree_pront.insert("", "end", values=(m, e), tags=(e,))
        self.txt_quadro.delete("1.0", "end")
        q = d["quadro"]
        self.txt_quadro.insert("end", f"QUADRO CONGELADO\nFalha que o gerou: {q['dtc'] or 'nenhuma'}\n\n")
        for n, v, u in q["valores"]:
            self.txt_quadro.insert("end", f"{n}: {v:.1f} {u}\n")

    def gerar_relatorio(self):
        if not hasattr(self, "diag"):
            return messagebox.showinfo(NOME, "Execute primeiro \"Ler diagnóstico completo\".")
        caminho = filedialog.asksaveasfilename(defaultextension=".html", filetypes=[("HTML", "*.html")],
                                               initialfile=f"relatorio_{datetime.date.today()}.html")
        if not caminho:
            return
        d, cfg = self.diag, self.cfg
        logo = ""
        if cfg["logo"] and os.path.isfile(cfg["logo"]):
            ext = os.path.splitext(cfg["logo"])[1].lstrip(".").lower().replace("jpg", "jpeg")
            with open(cfg["logo"], "rb") as fh:
                logo = f'<img src="data:image/{ext};base64,{base64.b64encode(fh.read()).decode()}" style="height:56px">'
        E = html.escape
        linhas = "".join(f"<tr><td>{cod}</td><td>{TIPO}</td><td>{E(descricao_dtc(cod))}</td></tr>"
                         for m, TIPO in ((3, "Confirmado"), (7, "Pendente"), (10, "Permanente")) for cod in d["dtc"][m]) \
            or "<tr><td colspan=3>Nenhuma falha registrada.</td></tr>"
        pront = "".join(f"<tr><td>{E(m)}</td><td>{E(e)}</td></tr>" for m, e in (d["pront"][2] if d["pront"] else []))
        doc = f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Relatório de diagnóstico</title>
<style>body{{font-family:Segoe UI,Arial;margin:32px;color:#1b1f2a}}h1{{color:{cfg['acento']}}}table{{border-collapse:collapse;width:100%;margin:10px 0 24px}}
td,th{{border:1px solid #d5dbe6;padding:6px 10px;text-align:left}}th{{background:#eef1f6}}.h{{display:flex;gap:16px;align-items:center}}</style>
<div class="h">{logo}<div><h1>Relatório de diagnóstico OBD-II</h1><div>{E(cfg['empresa'])} — {datetime.datetime.now():%d/%m/%Y %H:%M}</div></div></div>
<h3>Veículo</h3><table><tr><th>Montadora</th><td>{E(cfg['montadora'])}</td><th>Modelo</th><td>{E(cfg['modelo'])}</td></tr>
<tr><th>Ano</th><td>{E(cfg['ano'])}</td><th>Motor</th><td>{E(cfg['motor'])}</td></tr>
<tr><th>Placa</th><td>{E(cfg['placa'])}</td><th>Cliente</th><td>{E(cfg['cliente'])}</td></tr>
<tr><th>VIN</th><td>{E(d['vin'] or '—')}</td><th>Bateria</th><td>{d['tensao'] or '—'} V</td></tr></table>
<h3>Falhas</h3><table><tr><th>Código</th><th>Tipo</th><th>Descrição</th></tr>{linhas}</table>
<h3>Monitores de prontidão</h3><table><tr><th>Monitor</th><th>Estado</th></tr>{pront}</table>
<small>Gerado por {NOME}. Descrições genéricas SAE; consulte o manual do fabricante.</small></html>"""
        with open(caminho, "w", encoding="utf-8") as fh:
            fh.write(doc)
        webbrowser.open("file://" + caminho.replace("\\", "/"))

    def enviar_terminal(self):
        c = self.v_term.get().strip()
        if not c:
            return
        self.v_term.set("")
        self._job(lambda e: e.cmd(c, 6), lambda r: self._term_add(f">> {c}\n" + "\n".join(r) + "\n\n"))

    def _term_add(self, txt):
        self.term.configure(state="normal")
        self.term.insert("end", txt)
        self.term.see("end")
        self.term.configure(state="disabled")

    # ---------------------------------------------------------- tabela ao vivo
    def recarregar_tabela(self):
        self.params = vehicles.parametros_do_veiculo(self.cfg["montadora"], self.cfg["modelo"], self.cfg["ano"])
        if not hasattr(self, "tree") or not self.tree.winfo_exists():
            return
        self.tree.delete(*self.tree.get_children())
        for pid in sorted(PIDS):
            if self.elm is None or pid in self.suportados:
                self.tree.insert("", "end", iid=f"p{pid}", values=("☑" if pid in self.sel else "☐", f"{pid:02X}",
                                                                      PIDS[pid].nome, "—", self.un_chave(pid)))
        for i, p in enumerate(self.params):
            self.tree.insert("", "end", iid=f"c{i}", values=("☑" if f"c{i}" in self.sel else "☐", "FAB", p["nome"], "—", p.get("unidade", "")))

    def _chave_iid(self, iid):
        return int(iid[1:]) if iid.startswith("p") else iid

    def _clique_tabela(self, ev):
        iid = self.tree.identify_row(ev.y)
        if iid and self.tree.identify_column(ev.x) == "#1":
            ch = self._chave_iid(iid)
            if ch in self.sel:
                self.sel.discard(ch)
            else:
                self.sel.add(ch)
            self.tree.set(iid, "uso", "☑" if ch in self.sel else "☐")
            return "break"

    def _duplo_tabela(self, ev):
        iid = self.tree.identify_row(ev.y)
        if iid:
            ch = self._chave_iid(iid)
            self.grafico_chave = ch
            self.sel.add(ch)
            self.tree.set(iid, "uso", "☑")

    def marcar(self, tudo):
        self.sel = {self._chave_iid(i) for i in self.tree.get_children()} if tudo else set()
        for iid in self.tree.get_children():
            self.tree.set(iid, "uso", "☑" if self._chave_iid(iid) in self.sel else "☐")

    # ---------------------------------------------------------- gravação CSV
    def alternar_gravacao(self):
        if self.gravacao:
            return self.parar_gravacao()
        if not self.elm:
            return messagebox.showinfo(NOME, "Conecte-se primeiro.")
        chaves = sorted([k for k in self.sel if isinstance(k, int)]) + sorted(k for k in self.sel if not isinstance(k, int))
        if not chaves:
            return messagebox.showinfo(NOME, "Marque na coluna \"Ler\" os parâmetros que deseja gravar.")
        caminho = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                               initialfile=f"captura_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
        if not caminho:
            return
        f = open(caminho, "w", newline="", encoding="utf-8-sig")
        w = csv.writer(f, delimiter=";")
        w.writerow(["hora", "segundos"] + [f"{self.nome_chave(k)} ({self.un_chave(k)})" for k in chaves])
        self.gravacao = dict(f=f, w=w, chaves=chaves, t0=time.time())
        self.btn_rec.config(text="Parar gravação", cor="#FF9F0A", icone=self.icone("stop", 20, "#FF9F0A", False, "#FFFFFF"))

    def _gravar_linha(self):
        g = self.gravacao
        if g:
            try:
                g["w"].writerow([datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3], f"{time.time() - g['t0']:.2f}"] +
                                [("" if self.valores.get(k) is None else f"{self.valores[k]:.3f}".replace(".", ",")) for k in g["chaves"]])
            except Exception:
                pass

    def parar_gravacao(self):
        g, self.gravacao = self.gravacao, None
        if g:
            try:
                g["f"].close()
            except Exception:
                pass
        if hasattr(self, "btn_rec") and self.btn_rec.winfo_exists():
            self.btn_rec.config(text="Gravar CSV", cor="#FF453A", icone=self.icone("rec", 20, "#FF453A", False, "#FFFFFF"))

    # ---------------------------------------------------------- veículo
    def _troca_montadora(self):
        self.cb_modelo["values"] = vehicles.modelos(self.v["montadora"].get())
        self.v["modelo"].set("")

    def salvar_veiculo(self):
        for k, var in self.v.items():
            self.cfg[k] = var.get().strip()
        self.salvar_cfg()
        self.sel = {k for k in self.sel if isinstance(k, int)}
        self.reconstruir()
        self.nb.select(self.idx("Veículo"))

    def recarregar_params_tree(self):
        self.params = vehicles.parametros_do_veiculo(self.cfg["montadora"], self.cfg["modelo"], self.cfg["ano"])
        self.tree_par.delete(*self.tree_par.get_children())
        for p in self.params:
            self.tree_par.insert("", "end", values=(p["nome"], p["header"], p["comando"], p.get("unidade", "")))

    def importar_params(self):
        caminho = filedialog.askopenfilename(filetypes=[("JSON ou CSV", "*.json *.csv"), ("Todos", "*.*")])
        if not caminho:
            return
        try:
            n_p, n_m = vehicles.importar(caminho)
        except Exception as e:
            return messagebox.showerror(NOME, f"Falha ao importar: {e}")
        messagebox.showinfo(NOME, f"Importação concluída: {n_p} parâmetro(s) e {n_m} modelo(s) novos.")
        self.reconstruir()
        self.nb.select(self.idx("Veículo"))

    def exportar_modelo(self):
        caminho = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="modelo_parametros.csv")
        if caminho:
            vehicles.exportar_modelo_csv(caminho)
            messagebox.showinfo(NOME, "Modelo salvo. Preencha no Excel (separador ;) e importe de volta.")

    # ---------------------------------------------------------- configurações / logos
    def _set_acento(self, hx):
        self.cfg["acento"] = hx
        self.aplicar_config()

    def _escolher_cor(self):
        r = colorchooser.askcolor(color=self.cfg["acento"])
        if r and r[1]:
            self._set_acento(r[1])

    def escolher_logo(self):
        p = filedialog.askopenfilename(filetypes=[("Imagens", "*.png *.gif *.jpg *.jpeg"), ("Todos", "*.*")])
        if p:
            import shutil
            dest = os.path.join(pasta_usuario(), "logo_empresa" + os.path.splitext(p)[1].lower())
            shutil.copyfile(p, dest)
            self.cfg["logo"] = dest
            self.aplicar_config()

    def remover_logo(self):
        self.cfg["logo"] = ""
        self.aplicar_config()

    def abrir_pasta_logos(self):
        pasta = os.path.join(pasta_usuario(), "logos")
        os.makedirs(pasta, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(pasta)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", pasta])
            else:
                subprocess.Popen(["xdg-open", pasta])
        except Exception:
            messagebox.showinfo(NOME, pasta)

    def aplicar_config(self):
        if hasattr(self, "vc"):
            try:
                for k, var in self.vc.items():
                    val = var.get()
                    self.cfg[k] = int(val) if k == "intervalo_ms" and str(val).isdigit() else val
                escolhidos = [i.chave for i in INDS if self.v_ind[i.chave].get()]
                self.cfg["indicadores"] = escolhidos or list(IND_PADRAO)
            except Exception:
                pass
        self.salvar_cfg()
        self.reconstruir()
        self.nb.select(self.idx("Configurações"))

    # ---------------------------------------------------------- loops de UI
    def _tick_fila(self):
        try:
            while True:
                m = self.fila.get_nowait()
                if m[0] == "conectado":
                    _, elm, sup, info = m
                    self.elm, self.suportados, self.info, self.rodando = elm, set(sup), info, True
                    self.valores.clear()
                    self.hist.clear()
                    self.est_hist.clear()
                    self.cons_med = None
                    threading.Thread(target=self._loop, args=(elm,), daemon=True).start()
                    self.atualizar_status()
                    self.recarregar_tabela()
                elif m[0] == "erro_conexao":
                    self.atualizar_status()
                    messagebox.showerror(NOME, "Não foi possível conectar:\n" + m[1])
                elif m[0] == "ble_lista":
                    self.btn_ble.config(state="normal", text="Buscar adaptadores")
                    self.cb_ble["values"] = [f"{n} — {a}" for n, a in m[1]]
                    if m[1]:
                        self.cb_ble.set(self.cb_ble["values"][0])
                    else:
                        messagebox.showinfo(NOME, "Nenhum dispositivo BLE encontrado. Ligue a ignição, deixe o adaptador "
                                            "aceso e perto do PC, e feche o app do celular que esteja conectado a ele.")
                elif m[0] == "ble_erro":
                    self.btn_ble.config(state="normal", text="Buscar adaptadores")
                    messagebox.showerror(NOME, m[1])
                elif m[0] == "desconectado":
                    self.desconectar(m[1])
                elif m[0] == "job":
                    m[1](m[2])
                elif m[0] == "job_erro":
                    messagebox.showerror(NOME, "Erro na comunicação: " + m[1])
        except queue.Empty:
            pass
        self.after(100, self._tick_fila)

    def _ema(self):
        c, vel = self.consumo_kml(), self.valores.get(0x0D)
        if c is not None and vel is not None and vel > 5 and 0 < c < 60:
            self.cons_med = c if self.cons_med is None else self.cons_med * 0.92 + c * 0.08

    def _ui_painel(self):
        if not self.itens_painel:
            return
        for ch, obj in self.itens_painel.items():
            self.set_obj(obj, ch)
        veic = " ".join(x for x in (self.cfg["montadora"], self.cfg["modelo"], self.cfg["ano"]) if x) or "Veículo não definido"
        luz = ""
        if self.elm:
            luz = f"   |   MIL: {'ACESA' if self.info.get('mil') else 'apagada'}   |   Falhas: {self.info.get('n_dtc', 0)}"
        self.lbl_info.config(text=f"{veic}{luz}   |   Consumo e autonomia são estimativas")

    def _ui_vivo(self):
        if not (hasattr(self, "tree") and self.tree.winfo_exists()):
            return
        for iid in self.tree.get_children():
            ch = self._chave_iid(iid)
            self.tree.set(iid, "valor", self.fmt(ch, self.valores.get(ch)))
        serie = list(self.hist.get(self.grafico_chave, []))
        gc = self.grafico_chave
        if isinstance(gc, int) and not PIDS[gc].fmt:
            serie = [self.conv_unidade(PIDS[gc].unidade, v)[1] for v in serie]
        titulo = f"{self.nome_chave(gc)} ({self.un_chave(gc)})" if serie else "Gráfico"
        self.grafico.desenhar(serie, titulo)

    def _ui_comb(self):
        if not self.comb:
            return
        for ch in ("nivel", "litros", "autonomia", "cons", "lambda", "sonda", "stft", "ltft"):
            self.set_obj(self.comb[ch], ch)
        info = combustivel.identificar(self.valores, self.est_hist)
        self.comb["etanol"].set(info["etanol"])
        self.comb_card.itemconfig(self.comb_tipo, text=info["texto"])
        self.comb_card.itemconfig(self.comb_conf, text=("Confiança: " + info["conf"]) if info["conf"] != "—" else "")
        self.comb_card.itemconfig(self.comb_fonte, text=info["fonte"])
        v = self.valores
        txt, cor = combustivel.status_mistura(combustivel.lambda_medido(v), v.get(0x06), v.get(0x07))
        if (txt, cor) != self._ult_mistura:
            self.comb_mistura.definir(txt, icones.cor_hex(cor))
            self._ult_mistura = (txt, cor)
        nota = []
        if self.elm and 0x2F not in self.suportados:
            nota.append("Este veículo não informa o nível de combustível pela OBD-II (comum em alguns modelos).")
        if self.elm and 0x24 not in self.suportados and 0x34 not in self.suportados and 0x44 not in self.suportados:
            nota.append("Sonda lambda de banda larga não disponível: a estimativa do combustível pode não ser possível.")
        self.lbl_comb_nota.config(text=" ".join(nota))

    def _ui_dtc(self):
        if not self.dtc_tiles:
            return
        for ch, t in self.dtc_tiles.items():
            self.set_obj(t, ch)
        v = self.valores
        mp, ba, rpm, vel = v.get(0x0B), v.get(0x33), v.get(0x0C), v.get(0x0D)
        if mp is None:
            txt, cor = "Análise de pressão de admissão: sem dado de pressão do coletor (MAP) neste veículo ou desconectado.", "#8E8E93"
        elif rpm is None or rpm > 1300 or (vel or 0) > 2:
            txt, cor = "Análise de pressão de admissão: deixe o motor em marcha lenta e o carro parado para avaliar o vácuo do coletor.", "#8E8E93"
        else:
            vac = (ba or 101) - mp
            if vac >= 55:
                txt, cor = f"Vácuo em marcha lenta: {vac:.0f} kPa — dentro do esperado (indicativo de boa vedação do motor).", "#30D158"
            elif vac >= 40:
                txt, cor = f"Vácuo em marcha lenta: {vac:.0f} kPa — baixo. Pode indicar vazamento de ar, comando/ignição desregulados ou compressão reduzida.", "#FF9F0A"
            else:
                txt, cor = f"Vácuo em marcha lenta: {vac:.0f} kPa — muito baixo. Verifique vazamentos de vácuo, válvulas e a compressão dos cilindros.", "#FF453A"
        self.lbl_comp.config(text=txt, fg=cor)

    def _tick_ui(self):
        try:
            self._ema()
        except Exception:
            pass
        for fn in (self._ui_painel, self._ui_vivo, self._ui_comb, self._ui_dtc):
            try:
                fn()
            except Exception:
                pass
        self.after(250, self._tick_ui)

    def fechar(self):
        self.rodando = False
        self.parar_gravacao()
        if self.elm:
            try:
                self.elm.fechar()
            except Exception:
                pass
        self.salvar_cfg()
        self.destroy()


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    App().mainloop()


if __name__ == "__main__":
    main()
