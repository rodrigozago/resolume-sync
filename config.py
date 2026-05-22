# Configurações centrais do resolume-sync

# --- Rede OSC ---
OSC_IP = "192.168.24.3"
OSC_PORT = 7000

# --- Áudio ---
SAMPLE_RATE = 44100       # Hz
BUFFER_SIZE = 512         # amostras por bloco

# --- Suavização exponencial (EMA) ---
# 0.0 = sem resposta, 1.0 = sem suavização
SMOOTHING_ALPHA = 0.3

# --- Thresholds ---
# Onset: detecta quando energia atual excede média local em X vezes.
# Ex: 0.3 = dispara onset se energia estiver 30% acima da média local.
# Menor valor = mais sensível (mais onsets), maior = menos sensível.
ONSET_THRESHOLD = 0.3

# Silêncio: RMS mínimo para considerar onset/beat (evita ruído em silêncio)
BEAT_SILENCE_THRESHOLD = 0.005

# Intervalo mínimo entre beats em segundos (evita duplo-disparo)
MIN_BEAT_GAP_SEC = 0.25   # equivale a 240 BPM máximo

# --- Endereços OSC ---
# Permite remapear qualquer parâmetro sem alterar o restante do código
OSC_ADDRESSES = {
    "beat_tap":    "/composition/tempocontroller/tap",
    "bpm":         "/composition/bpm",
    "low":         "/composition/layers/1/video/opacity",
    "mid":         "/composition/layers/2/video/opacity",
    "high":        "/composition/layers/3/video/opacity",
    "onset":       "/composition/layers/1/effects/1/param/amount",
}

# --- Bandas de frequência (Hz) ---
BAND_LOW  = (20,   250)    # graves
BAND_MID  = (250,  4000)   # médios
BAND_HIGH = (4000, 20000)  # agudos
