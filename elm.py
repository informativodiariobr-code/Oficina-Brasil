# -*- coding: utf-8 -*-
"""Comunicação com adaptadores ELM327 (Bluetooth SPP/COM, Wi-Fi TCP) + simulador."""
import math
import re
import socket
import threading
import time

from pids import PIDS


class ELMErro(Exception):
    pass


def listar_portas():
    try:
        from serial.tools import list_ports
        return [(p.device, p.description or "") for p in sorted(list_ports.comports())]
    except Exception:
        return []


# ---------------------------------------------------------------- transportes
class SerialTransporte:
    """Serve para Bluetooth Clássico (porta COM virtual criada ao parear no Windows/Linux) e USB."""

    def __init__(self, porta, baud=38400):
        self.porta, self.baud, self.s = porta, baud, None

    def abrir(self):
        import serial
        self.s = serial.Serial(self.porta, self.baud, timeout=0.1, write_timeout=2)

    def fechar(self):
        try:
            self.s and self.s.close()
        except Exception:
            pass

    def limpar(self):
        self.s.reset_input_buffer()

    def escrever(self, b):
        self.s.write(b)

    def ler_ate_prompt(self, timeout):
        fim, buf = time.time() + timeout, b""
        while time.time() < fim:
            buf += self.s.read(256)
            if b">" in buf:
                return buf.decode("ascii", "ignore")
        raise ELMErro("Adaptador não respondeu (tempo esgotado)")


class TcpTransporte:
    def __init__(self, host="192.168.0.10", porta=35000):
        self.host, self.porta, self.s = host, int(porta), None

    def abrir(self):
        self.s = socket.create_connection((self.host, self.porta), timeout=5)
        self.s.settimeout(0.1)

    def fechar(self):
        try:
            self.s and self.s.close()
        except Exception:
            pass

    def limpar(self):
        try:
            while self.s.recv(512):
                pass
        except Exception:
            pass

    def escrever(self, b):
        self.s.sendall(b)

    def ler_ate_prompt(self, timeout):
        fim, buf = time.time() + timeout, b""
        while time.time() < fim:
            try:
                buf += self.s.recv(256)
            except socket.timeout:
                pass
            if b">" in buf:
                return buf.decode("ascii", "ignore")
        raise ELMErro("Adaptador não respondeu (tempo esgotado)")


class SimTransporte:
    """Simula um ELM327 + veículo flex (demonstração sem hardware)."""
    VIN = "9BX0SIM0000000001"

    def abrir(self):
        self.t0, self.resp, self.espacos = time.time(), "", True

    def fechar(self):
        pass

    def limpar(self):
        pass

    def escrever(self, b):
        c = b.decode().strip().upper().replace(" ", "")
        if c == "ATS0":
            self.espacos = False
        elif c in ("ATS1", "ATZ"):
            self.espacos = True
        r = self._responder(c)
        if not self.espacos and not c.startswith("AT"):
            r = "\r".join(l.replace(" ", "") if not l.startswith("NO") else l for l in r.split("\r"))
        self.resp = r

    def ler_ate_prompt(self, timeout):
        time.sleep(0.015)
        return self.resp + "\r\r>"

    def _valores(self):
        t = time.time() - self.t0
        s = 0.5 + 0.5 * math.sin(t / 5)
        rpm = 850 + 2400 * s
        vel = max(0, 70 * (0.5 + 0.5 * math.sin(t / 7 - 1)) - 5)
        w = lambda v: [int(v) >> 8 & 255, int(v) & 255]
        return {
            0x04: [int((25 + 40 * s) * 2.55)], 0x05: [int(min(92, 40 + t * 2) + 40)],
            0x06: [int(128 + 4 * math.sin(t))], 0x07: [int(128 + 2)],
            0x0B: [int(35 + 40 * s)], 0x0C: w(rpm * 4), 0x0D: [int(vel)],
            0x14: [int((0.45 + 0.4 * math.sin(t * 3)) * 200), 255],
            0x24: w((1 + 0.03 * math.sin(t * 2)) * 32768) + [0, 0],
            0x0E: [int((12 + 10 * s + 64) * 2)], 0x0F: [int(32 + 40)],
            0x10: w((3 + 25 * s) * 100), 0x11: [int((12 + 50 * s) * 2.55)], 0x1F: w(t),
            0x2F: [int(62 * 2.55)], 0x33: [101], 0x42: w((13.9 + 0.2 * math.sin(t)) * 1000),
            0x46: [int(27 + 40)], 0x51: [3 if False else 9], 0x52: [int(27 * 2.55)],
            0x5C: [int(min(95, 35 + t) + 40)], 0x5E: w((1 + 9 * s) * 20),
        }

    def _mascara(self, base):
        pids, m = self._valores(), 0
        for i in range(32):
            if base + i + 1 in pids or base + i + 1 == 0x01 and base == 0:
                m |= 1 << (31 - i)
        if any(p > base + 0x20 for p in pids) or (base == 0):
            m |= 1
        return " ".join(f"{(m >> s) & 255:02X}" for s in (24, 16, 8, 0))

    def _responder(self, c):
        if c.startswith("AT"):
            return {"ATZ": "\rELM327 v1.5", "ATI": "ELM327 v1.5",
                    "ATDP": "AUTO, ISO 15765-4 (CAN 11/500)",
                    "ATRV": f"{13.9 + 0.1 * math.sin(time.time()):.1f}V"}.get(c, "OK")
        if c in ("0100", "0120", "0140", "0160"):
            return "41 %s %s" % (c[2:], self._mascara(int(c[2:], 16)))
        if c == "0101":
            return "41 01 82 07 E5 04"
        if c == "03":
            return "43 02 01 33 04 20 00 00"
        if c == "07":
            return "47 01 03 01 00 00 00 00"
        if c == "0A":
            return "4A 00"
        if c == "04":
            return "44"
        if c == "0902":
            d = [0x49, 0x02, 0x01] + [ord(x) for x in self.VIN]
            linhas = ["014", "0: " + " ".join(f"{x:02X}" for x in d[:6])]
            for i, k in enumerate(range(6, len(d), 7), 1):
                linhas.append(f"{i}: " + " ".join(f"{x:02X}" for x in d[k:k + 7]))
            return "\r".join(linhas)
        v = self._valores()
        m = re.fullmatch(r"01([0-9A-F]{2})", c)
        if m and int(m.group(1), 16) in v:
            return "41 %s %s" % (m.group(1), " ".join(f"{x:02X}" for x in v[int(m.group(1), 16)]))
        if c == "020200":
            return "42 02 00 01 33"
        m = re.fullmatch(r"02([0-9A-F]{2})00", c)
        if m and int(m.group(1), 16) in v:
            return "42 %s 00 %s" % (m.group(1), " ".join(f"{x:02X}" for x in v[int(m.group(1), 16)]))
        return "NO DATA"


# ---------------------------------------------------------------- ELM327
_ERROS = ("UNABLE TO CONNECT", "CAN ERROR", "BUS ERROR", "BUS BUSY", "FB ERROR", "DATA ERROR",
          "BUFFER FULL", "STOPPED", "NO DATA", "?")


class ELM327:
    def __init__(self, transporte):
        self.t, self.lock = transporte, threading.RLock()
        self.versao = self.protocolo = ""

    # -- baixo nível
    def cmd(self, c, timeout=2.0):
        with self.lock:
            self.t.limpar()
            self.t.escrever((c + "\r").encode())
            bruto = self.t.ler_ate_prompt(timeout)
        linhas = [l.replace(">", "").strip() for l in re.split(r"[\r\n]+", bruto)]
        return [l for l in linhas if l and l.upper() != c.upper()]

    @staticmethod
    def _tem_erro(linhas):
        j = " ".join(linhas).upper()
        return any(e in j for e in _ERROS)

    @staticmethod
    def mensagens(linhas):
        """Converte linhas de resposta em listas de bytes (une quadros multi-frame 0:,1:,2:)."""
        msgs = []
        for l in linhas:
            l = l.strip().upper()
            if re.fullmatch(r"[0-9A-F]{3}", l):      # linha de comprimento (multi-frame)
                continue
            m = re.match(r"^([0-9A-F]):\s*(.*)$", l)
            corpo, idx = (m.group(2), int(m.group(1), 16)) if m else (l, 0)
            compacto = corpo.replace(" ", "")
            if not compacto or len(compacto) % 2 or not re.fullmatch(r"[0-9A-F]+", compacto):
                continue
            dados = [int(compacto[i:i + 2], 16) for i in range(0, len(compacto), 2)]
            if m and idx > 0 and msgs:
                msgs[-1].extend(dados)
            else:
                msgs.append(dados)
        return msgs

    # -- conexão
    def conectar(self):
        self.t.abrir()
        r = " ".join(self.cmd("ATZ", 4))
        if "ELM" not in r.upper():
            r = " ".join(self.cmd("ATI", 3))
            if "ELM" not in r.upper():
                raise ELMErro("O dispositivo não respondeu como ELM327")
        self.versao = re.search(r"ELM\w*\s*v?[\d.]+", r, re.I).group(0) if re.search(r"ELM\w*\s*v?[\d.]+", r, re.I) else "ELM327"
        time.sleep(0.5)
        for c in ("ATE0", "ATL0", "ATS1", "ATH0", "ATAT1", "ATSP0"):
            try:
                self.cmd(c)
            except ELMErro:
                pass
        r = self.cmd("0100", 40)
        if not self.mensagens(r):
            r = self.cmd("0100", 40)          # 2ª tentativa: a busca de protocolo às vezes falha na 1ª
        if not self.mensagens(r):
            raise ELMErro("Adaptador conectado, mas sem resposta da ECU.\nResposta do adaptador: "
                          + (" | ".join(r) or "(vazia)") + "\nLigue a ignição, confira se o adaptador está bem "
                          "encaixado na porta OBD-II e tente novamente.")
        self.protocolo = " ".join(self.cmd("ATDP"))

    def fechar(self):
        self.t.fechar()

    def tensao(self):
        try:
            return float(re.search(r"[\d.]+", " ".join(self.cmd("ATRV"))).group(0))
        except Exception:
            return None

    # -- consultas
    def query(self, modo, pid):
        linhas = self.cmd(f"{modo:02X}{pid:02X}", 3)
        for m in self.mensagens(linhas):
            if len(m) >= 2 and m[0] == modo + 0x40 and m[1] == pid:
                return m[2:]
        return None

    def pids_suportados(self):
        res = []
        for base in range(0x00, 0xE0, 0x20):
            d = self.query(1, base)
            if not d or len(d) < 4:
                break
            mask = int.from_bytes(bytes(d[:4]), "big")
            res += [base + i + 1 for i in range(32) if mask & (1 << (31 - i))]
            if not mask & 1:
                break
        return sorted(set(res))

    def prontidao(self):
        d = self.query(1, 1)
        if not d:
            return None
        from pids import decodificar_prontidao
        return decodificar_prontidao(d)

    def ler_dtcs(self, modo=3):
        resp, codigos = modo + 0x40, []
        for m in self.mensagens(self.cmd(f"{modo:02X}", 5)):
            if not m or m[0] != resp:
                continue
            d = m[1:]
            if len(d) % 2 == 1:
                d = d[1:]
            for i in range(0, len(d) - 1, 2):
                a, b = d[i], d[i + 1]
                if a == 0 and b == 0:
                    continue
                c = "PCBU"[a >> 6] + str((a >> 4) & 3) + f"{a & 15:X}{b:02X}"
                if c not in codigos:
                    codigos.append(c)
        return codigos

    def limpar_dtcs(self):
        return any(m and m[0] == 0x44 for m in self.mensagens(self.cmd("04", 5)))

    def vin(self):
        chars = []
        for m in self.mensagens(self.cmd("0902", 6)):
            if len(m) > 3 and m[0] == 0x49 and m[1] == 0x02:
                chars += [x for x in m[3:] if 48 <= x <= 90]
        return "".join(chr(x) for x in chars)[-17:] or None

    def quadro_congelado(self):
        r = {"dtc": None, "valores": []}
        for m in self.mensagens(self.cmd("020200", 3)):
            if len(m) >= 5 and m[0] == 0x42 and m[1] == 2:
                a, b = m[3], m[4]
                if a or b:
                    r["dtc"] = "PCBU"[a >> 6] + str((a >> 4) & 3) + f"{a & 15:X}{b:02X}"
        for pid in (0x04, 0x05, 0x06, 0x07, 0x0B, 0x0C, 0x0D, 0x0F, 0x11):
            for m in self.mensagens(self.cmd(f"02{pid:02X}00", 3)):
                if len(m) >= 4 and m[0] == 0x42 and m[1] == pid and len(m) - 3 >= PIDS[pid].n:
                    r["valores"].append((PIDS[pid].nome, PIDS[pid].fn(m[3:]), PIDS[pid].unidade))
        return r

    def consulta_bruta(self, header, comando):
        """Serviço personalizado (ex.: modo 22). Retorna bytes após o eco do comando."""
        n = len(comando) // 2
        with self.lock:
            self.cmd("ATSH" + header)
            try:
                linhas = self.cmd(comando, 4)
            finally:
                self.cmd("ATSH7DF")
        alvo = [int(comando[i:i + 2], 16) for i in range(0, n * 2, 2)]
        alvo[0] += 0x40
        for m in self.mensagens(linhas):
            if m[:n] == alvo:
                return m[n:]
        return None
