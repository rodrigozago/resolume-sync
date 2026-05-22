"""
resolume-sync — sincronização de áudio em tempo real com o Resolume Avenue/Arena.

Fluxo:
  sounddevice captura áudio → AudioAnalyzer extrai características → OSCSender envia para o Resolume
"""

import sys
import queue
import threading

import numpy as np
import sounddevice as sd

import config
from analyzer import AudioAnalyzer
from osc_sender import OSCSender


# Fila thread-safe: o callback de áudio publica, a thread principal consome
_audio_queue: queue.Queue = queue.Queue(maxsize=64)
_running = threading.Event()
_running.set()


# ------------------------------------------------------------------
# Listagem de dispositivos
# ------------------------------------------------------------------

def listar_dispositivos():
    """Exibe todos os dispositivos de entrada disponíveis e retorna a lista."""
    print("\n=== Dispositivos de entrada de áudio disponíveis ===")
    dispositivos = []
    for idx, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            print(f"  [{idx}] {dev['name']}  "
                  f"(canais: {dev['max_input_channels']}, "
                  f"SR padrão: {int(dev['default_samplerate'])} Hz)")
            dispositivos.append(idx)
    print()
    return dispositivos


def escolher_dispositivo(disponiveis: list) -> int:
    """Solicita ao usuário que escolha um dispositivo pelo índice."""
    while True:
        try:
            entrada = input("Digite o índice do dispositivo de entrada (Enter = padrão do sistema): ").strip()
            if entrada == "":
                return None  # usa o padrão do sounddevice
            idx = int(entrada)
            if idx in disponiveis:
                return idx
            print(f"  Índice inválido. Escolha entre: {disponiveis}")
        except ValueError:
            print("  Por favor, digite um número inteiro.")
        except KeyboardInterrupt:
            print("\nInterrompido pelo usuário.")
            sys.exit(0)


# ------------------------------------------------------------------
# Callback de áudio (roda em thread de alta prioridade)
# ------------------------------------------------------------------

def _audio_callback(indata: np.ndarray, frames: int,
                    time_info, status):
    """
    Chamado pelo sounddevice a cada BUFFER_SIZE amostras.
    Apenas enfileira os dados para processamento na thread principal.
    Nunca lança exceção — erros de fila são descartados silenciosamente.
    """
    if status:
        # Reporta overflows/underflows sem interromper o stream
        print(f"[áudio] {status}", file=sys.stderr)

    try:
        _audio_queue.put_nowait(indata.copy())
    except queue.Full:
        pass  # descarta bloco se o consumidor estiver atrasado


# ------------------------------------------------------------------
# Loop principal de processamento
# ------------------------------------------------------------------

def _loop_processamento(analyzer: AudioAnalyzer, sender: OSCSender):
    """
    Consome blocos da fila, analisa e envia OSC.
    Roda na thread principal para manter o callback de áudio leve.
    """
    beat_count  = 0
    bloco_count = 0
    DEBUG_AUDIO_INTERVAL = 20   # exibe nível de áudio a cada N blocos

    while _running.is_set():
        try:
            bloco = _audio_queue.get(timeout=0.5)
        except queue.Empty:
            continue

        bloco_count += 1

        try:
            resultado = analyzer.process(bloco)
        except Exception as exc:
            print(f"[analyzer] Erro: {exc}", file=sys.stderr)
            continue

        # --- DEBUG: nível de áudio a cada ~230ms ---
        if bloco_count % DEBUG_AUDIO_INTERVAL == 0:
            rms = float(np.sqrt(np.mean(bloco ** 2) + 1e-12))
            barras = int(rms * 40 / 0.1)          # escala visual
            barra = ("█" * min(barras, 40)).ljust(40)
            silencio = " [SILÊNCIO]" if rms < config.BEAT_SILENCE_THRESHOLD else ""
            print(f"[AUDIO] RMS:{rms:.4f}  |{barra}|{silencio}")

        # --- Envia OSC e loga cada mensagem ---
        sender.send_all(resultado, debug=True)

        # --- Beat ---
        if resultado["is_beat"]:
            beat_count += 1
            onset_tag = " | ONSET" if resultado["is_onset"] else ""
            print(
                f"BEAT #{beat_count:04d}  "
                f"BPM: {resultado['bpm']:6.1f}  "
                f"LOW: {resultado['low']:.2f}  "
                f"MID: {resultado['mid']:.2f}  "
                f"HIGH: {resultado['high']:.2f}"
                f"{onset_tag}"
            )


# ------------------------------------------------------------------
# Ponto de entrada
# ------------------------------------------------------------------

def main():
    print("╔══════════════════════════════════════╗")
    print("║        resolume-sync  v1.0           ║")
    print("║  Sincronização de áudio via OSC      ║")
    print("╚══════════════════════════════════════╝")
    print(f"\nAlvo OSC: {config.OSC_IP}:{config.OSC_PORT}")
    print(f"Sample rate: {config.SAMPLE_RATE} Hz  |  Buffer: {config.BUFFER_SIZE} samples")

    disponiveis = listar_dispositivos()
    device_idx = escolher_dispositivo(disponiveis)

    analyzer = AudioAnalyzer()
    sender   = OSCSender()

    print("\nIniciando captura... Pressione Ctrl+C para parar.\n")

    try:
        with sd.InputStream(
            device=device_idx,
            channels=1,
            samplerate=config.SAMPLE_RATE,
            blocksize=config.BUFFER_SIZE,
            dtype="float32",
            callback=_audio_callback,
        ):
            _loop_processamento(analyzer, sender)

    except KeyboardInterrupt:
        print("\n\nEncerrando resolume-sync. Até a próxima!")
    except sd.PortAudioError as exc:
        print(f"\n[ERRO] Falha ao abrir o dispositivo de áudio: {exc}")
        sys.exit(1)
    finally:
        _running.clear()


if __name__ == "__main__":
    main()
