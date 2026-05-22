"""
Módulo de envio de mensagens OSC para o Resolume Avenue/Arena.

Todos os endereços são lidos de config.OSC_ADDRESSES, nunca hardcoded aqui.
"""

from pythonosc import udp_client
import config


class OSCSender:
    """
    Encapsula o cliente UDP-OSC e expõe métodos semânticos para
    cada parâmetro que o resolume-sync controla no Resolume.
    """

    def __init__(self):
        self._client = udp_client.SimpleUDPClient(config.OSC_IP, config.OSC_PORT)
        self._addr = config.OSC_ADDRESSES

    # ------------------------------------------------------------------
    # Envio individual de parâmetros
    # ------------------------------------------------------------------

    def send_beat_tap(self):
        """Envia um tap de beat para o controlador de tempo do Resolume."""
        self._send(self._addr["beat_tap"], 1)

    def send_bpm(self, bpm: float):
        """Envia o BPM calculado para o parâmetro de tempo do Resolume."""
        self._send(self._addr["bpm"], float(bpm))

    def send_low(self, value: float):
        """Envia energia de graves (0–1) para a opacidade da layer 1."""
        self._send(self._addr["low"], float(value))

    def send_mid(self, value: float):
        """Envia energia de médios (0–1) para a opacidade da layer 2."""
        self._send(self._addr["mid"], float(value))

    def send_high(self, value: float):
        """Envia energia de agudos (0–1) para a opacidade da layer 3."""
        self._send(self._addr["high"], float(value))

    def send_onset(self, strength: float):
        """Envia força do onset (0–1) para o efeito configurado na layer 1."""
        self._send(self._addr["onset"], float(strength))

    # ------------------------------------------------------------------
    # Método conveniente que envia tudo de uma vez
    # ------------------------------------------------------------------

    def send_all(self, result: dict, debug: bool = False):
        """
        Recebe o dicionário retornado por AudioAnalyzer.process() e
        despacha todas as mensagens OSC correspondentes.
        debug=True loga cada envio no terminal.
        """
        if result["is_beat"]:
            self._send(self._addr["beat_tap"], 1, debug)
        self._send(self._addr["bpm"],    float(result["bpm"]),       debug)
        self._send(self._addr["low"],    float(result["low"]),        debug)
        self._send(self._addr["mid"],    float(result["mid"]),        debug)
        self._send(self._addr["high"],   float(result["high"]),       debug)
        self._send(self._addr["onset"],  float(result["onset_str"]),  debug)

    # ------------------------------------------------------------------
    # Interno
    # ------------------------------------------------------------------

    def _send(self, address: str, value, debug: bool = False):
        """Envia uma mensagem OSC. Erros são logados mas não propagados."""
        try:
            self._client.send_message(address, value)
            if debug:
                print(f"[OSC →] {address}  =  {value}")
        except Exception as exc:
            print(f"[OSC ERRO] {address}: {exc}")
