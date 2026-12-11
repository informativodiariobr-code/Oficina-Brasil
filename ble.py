# -*- coding: utf-8 -*-
"""Transporte Bluetooth Low Energy (BLE) para adaptadores ELM327 que não criam porta COM.
Requer Windows 10/11 (ou Linux/macOS) e a biblioteca 'bleak'. Importada só quando usada,
para o programa continuar abrindo normalmente no Windows 7."""
import asyncio
import sys
import threading
import time

from elm import ELMErro

BASE = "-0000-1000-8000-00805f9b34fb"
# Serviços usados por adaptadores ELM327 BLE comuns (FFF0, FFE0, 18F0, Nordic UART, OBDLink)
CONHECIDOS = ["0000fff0" + BASE, "0000ffe0" + BASE, "000018f0" + BASE,
              "6e400001-b5a3-f393-e0a9-e50e24dcca9e", "e7810a71-73ae-499d-8c15-faa9aef0c3f2"]
IGNORAR = {"1800", "1801", "180a"}


def _carregar():
    if sys.platform == "win32" and sys.getwindowsversion().major < 10:
        raise ELMErro("Bluetooth LE exige Windows 10 ou 11. No Windows 7 use um adaptador Bluetooth clássico "
                      "(porta COM).")
    try:
        import bleak
        return bleak
    except Exception as e:
        raise ELMErro(f"Suporte a Bluetooth LE indisponível: {e}")


class _Loop:
    """Loop asyncio em thread própria (a interface Tk fica livre)."""

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def rodar(self, coro, timeout):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(timeout)

    def parar(self):
        self.loop.call_soon_threadsafe(self.loop.stop)


def buscar_dispositivos(segundos=6):
    """Retorna [(nome, endereço)] dos dispositivos BLE próximos."""
    bleak = _carregar()
    loop = _Loop()
    try:
        devs = loop.rodar(bleak.BleakScanner.discover(timeout=segundos), segundos + 15)
    except Exception as e:
        raise ELMErro(f"Falha ao buscar dispositivos BLE: {e}")
    finally:
        loop.parar()
    res = [(d.name or "(sem nome)", d.address) for d in devs]
    return sorted(res, key=lambda x: (x[0] == "(sem nome)", x[0].lower()))


class BleTransporte:
    def __init__(self, endereco):
        self.endereco = endereco
        self.cli = self.loop = None
        self.buf, self.lock = bytearray(), threading.Lock()
        self.c_rx = self.c_tx = None
        self.com_resposta = False

    def abrir(self):
        bleak = _carregar()
        self.loop = _Loop()
        try:
            self.loop.rodar(self._conectar(bleak), 45)
        except ELMErro:
            self.fechar()
            raise
        except Exception as e:
            self.fechar()
            raise ELMErro(f"Falha na conexão BLE: {e}")

    async def _conectar(self, bleak):
        self.cli = bleak.BleakClient(self.endereco, timeout=20)
        await self.cli.connect()
        servicos = list(self.cli.services)

        def curtos(s):
            return s.uuid[4:8] if s.uuid.endswith(BASE) else ""

        uteis = [s for s in servicos if curtos(s) not in IGNORAR]
        rx = lambda s: [c for c in s.characteristics if "notify" in c.properties or "indicate" in c.properties]
        tx = lambda s: [c for c in s.characteristics
                        if "write" in c.properties or "write-without-response" in c.properties]
        completos = [s for s in uteis if rx(s) and tx(s)]
        completos.sort(key=lambda s: CONHECIDOS.index(s.uuid.lower()) if s.uuid.lower() in CONHECIDOS else 99)
        if completos:
            self.c_rx, self.c_tx = rx(completos[0])[0], tx(completos[0])[0]
        else:
            todos_rx = [c for s in uteis for c in rx(s)]
            todos_tx = [c for s in uteis for c in tx(s)]
            if not (todos_rx and todos_tx):
                raise ELMErro("Dispositivo BLE sem canal serial reconhecido (não parece um ELM327).")
            self.c_rx, self.c_tx = todos_rx[0], todos_tx[0]
        self.com_resposta = "write-without-response" not in self.c_tx.properties
        await self.cli.start_notify(self.c_rx, self._ao_receber)

    def _ao_receber(self, _origem, dados):
        with self.lock:
            self.buf.extend(bytes(dados))

    def fechar(self):
        try:
            if self.cli and self.loop:
                self.loop.rodar(self.cli.disconnect(), 8)
        except Exception:
            pass
        try:
            self.loop and self.loop.parar()
        except Exception:
            pass

    def limpar(self):
        with self.lock:
            self.buf.clear()

    def escrever(self, b):
        async def enviar():
            for i in range(0, len(b), 20):
                await self.cli.write_gatt_char(self.c_tx, b[i:i + 20], response=self.com_resposta)
        self.loop.rodar(enviar(), 10)

    def ler_ate_prompt(self, timeout):
        fim = time.time() + timeout
        while time.time() < fim:
            with self.lock:
                if b">" in self.buf:
                    texto = bytes(self.buf).decode("ascii", "ignore")
                    self.buf.clear()
                    return texto
            time.sleep(0.02)
        raise ELMErro("Adaptador não respondeu (tempo esgotado)")
