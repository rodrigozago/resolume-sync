"""
Módulo de análise de áudio em tempo real.

Implementado com scipy + numpy puro — compatível com Python 3.9+ incluindo 3.14.
Substitui aubio, que não compila com NumPy 2.x / Python 3.14.

Algoritmos:
  - Onset: energia RMS do bloco vs. média local (janela deslizante ~1.5s)
  - Beat:  onset com gap mínimo; BPM estimado via mediana dos intervalos recentes
  - Bandas: FFT com janela Hann + energia RMS por faixa de Hz; normalização adaptativa
"""

import numpy as np
import config


class AudioAnalyzer:
    # Intervalo máximo entre beats para considerar BPM válido (30 BPM mín.)
    _MAX_BEAT_GAP_SEC = 2.0

    def __init__(self):
        sr  = config.SAMPLE_RATE
        buf = config.BUFFER_SIZE

        self._sr  = sr
        self._buf = buf
        self._blocks_per_sec = sr / buf   # ≈ 86 blocos/s para 512 @ 44100

        # Janela deslizante de energia RMS (~1.5 s) para calcular média local
        hist_len = max(4, int(self._blocks_per_sec * 1.5))
        self._energy_ring = np.zeros(hist_len)
        self._ring_pos    = 0

        # Rastreamento de batida
        self._block_num        = 0
        self._last_beat_block  = -99999
        self._intervals        = []     # últimos N intervalos entre beats (em blocos)
        self._bpm              = 120.0
        self._prev_rms         = 0.0

        # Pico espectral adaptativo para normalização (decai lentamente)
        self._spec_peak = 1e-6

        # Estado de suavização EMA para cada saída
        self._smooth = {"low": 0.0, "mid": 0.0, "high": 0.0, "onset": 0.0}

        # Frequências dos bins FFT (calculadas uma vez, não a cada bloco)
        self._fft_freqs = np.fft.rfftfreq(buf, d=1.0 / sr)
        self._hann_win  = np.hanning(buf)

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    def process(self, samples: np.ndarray) -> dict:
        """
        Processa um bloco de amostras e retorna:
            is_beat    (bool)         — batida detectada neste bloco
            bpm        (float)        — BPM estimado
            is_onset   (bool)         — ataque de energia detectado
            onset_str  (float 0–1)   — força do ataque (suavizada)
            low        (float 0–1)   — energia graves (suavizada)
            mid        (float 0–1)   — energia médios (suavizada)
            high       (float 0–1)   — energia agudos (suavizada)
        """
        audio = samples.astype(np.float32).flatten()

        # Energia RMS do bloco atual
        rms = float(np.sqrt(np.mean(audio ** 2) + 1e-12))

        # Média local (janela deslizante)
        self._energy_ring[self._ring_pos % len(self._energy_ring)] = rms
        self._ring_pos += 1
        local_avg = float(np.mean(self._energy_ring))

        # ---- Detecção de onset ----
        # Onset quando energia atual excede a média local em ONSET_THRESHOLD
        # e a energia está aumentando (derivada positiva)
        exceeds = rms > local_avg * (1.0 + config.ONSET_THRESHOLD)
        rising  = rms > self._prev_rms
        loud    = rms > config.BEAT_SILENCE_THRESHOLD
        self._prev_rms = rms

        is_onset = bool(exceeds and rising and loud)

        # ---- Detecção de beat ----
        # Beat = onset com gap mínimo desde o último beat
        is_beat = False
        if is_onset:
            blocks_since = self._block_num - self._last_beat_block
            gap_sec = blocks_since / self._blocks_per_sec

            if gap_sec >= config.MIN_BEAT_GAP_SEC:
                is_beat = True

                # Atualiza estimativa de BPM com intervalo válido
                if gap_sec <= self._MAX_BEAT_GAP_SEC:
                    self._intervals.append(blocks_since)
                    self._intervals = self._intervals[-16:]  # mantém últimos 16
                    med = float(np.median(self._intervals))
                    self._bpm = 60.0 * self._blocks_per_sec / med

                self._last_beat_block = self._block_num

        self._block_num += 1

        # ---- Bandas espectrais ----
        low, mid, high = self._spectral_bands(audio)

        # Força do onset: quanto a energia excede a média local (0–1)
        excess = max(0.0, rms / (local_avg + 1e-9) - 1.0)
        onset_str = min(excess, 1.0)

        return {
            "is_beat":   is_beat,
            "bpm":       self._bpm,
            "is_onset":  is_onset,
            "onset_str": self._ema("onset", onset_str),
            "low":       self._ema("low",   low),
            "mid":       self._ema("mid",   mid),
            "high":      self._ema("high",  high),
        }

    # ------------------------------------------------------------------
    # Internos
    # ------------------------------------------------------------------

    def _spectral_bands(self, audio: np.ndarray):
        """
        Calcula energia RMS de cada banda de frequência via FFT.
        Normalização adaptativa: o pico histórico decai a 0.05%/bloco,
        garantindo que os valores fiquem entre 0–1 independente do volume.
        """
        fft_mag = np.abs(np.fft.rfft(audio * self._hann_win))

        def band_rms(f_low, f_high):
            mask = (self._fft_freqs >= f_low) & (self._fft_freqs < f_high)
            if not np.any(mask):
                return 0.0
            return float(np.sqrt(np.mean(fft_mag[mask] ** 2)))

        low  = band_rms(*config.BAND_LOW)
        mid  = band_rms(*config.BAND_MID)
        high = band_rms(*config.BAND_HIGH)

        # Atualiza pico adaptativo com decaimento lento
        peak = max(low, mid, high, 1e-6)
        self._spec_peak = max(self._spec_peak * 0.9995, peak)

        scale = 1.0 / self._spec_peak
        return (
            min(low  * scale, 1.0),
            min(mid  * scale, 1.0),
            min(high * scale, 1.0),
        )

    def _ema(self, key: str, value: float) -> float:
        """Suavização exponencial: smoothed = alpha*new + (1-alpha)*prev."""
        alpha = config.SMOOTHING_ALPHA
        s = alpha * value + (1.0 - alpha) * self._smooth[key]
        self._smooth[key] = s
        return s
