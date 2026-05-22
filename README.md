# resolume-sync

Sincronização de áudio em tempo real com **Resolume Avenue / Arena** via OSC.

Analisa o áudio do sistema com `aubio` (beat, onset, FFT) e envia os valores para o Resolume usando o protocolo OSC, permitindo que layers, efeitos e parâmetros respondam ao áudio automaticamente.

---

## Requisitos

| Ferramenta | Versão mínima |
|---|---|
| Python | 3.8+ |
| aubio | 0.4.9 |
| python-osc | 1.8.3 |
| sounddevice | 0.4.6 |
| numpy | 1.26.4 |

> **Linux:** pode ser necessário instalar `libaubio` via apt antes do pip:
> ```bash
> sudo apt install libaubio-dev portaudio19-dev
> ```
>
> **macOS:** `brew install aubio portaudio`

---

## Instalação

```bash
git clone https://github.com/seu-usuario/resolume-sync
cd resolume-sync
pip install -r requirements.txt
```

---

## Configurando o Resolume para receber OSC

1. Abra o Resolume Avenue ou Arena.
2. Vá em **Output → OSC**.
3. Marque **Output OSC** como ativado.
4. Defina o **Output IP** como `127.0.0.1` (ou o IP da máquina que roda este script).
5. Defina a **Output port** como `7000`.
6. Clique em **Apply**.

> Para descobrir endereços OSC de qualquer parâmetro no Resolume: passe o mouse sobre o parâmetro desejado e veja o endereço exibido na barra inferior da interface.

---

## Como rodar

```bash
python main.py
```

Na inicialização, o script lista os dispositivos de entrada disponíveis e pede que você escolha um pelo índice. Pressione **Enter** para usar o dispositivo padrão do sistema.

```
=== Dispositivos de entrada de áudio disponíveis ===
  [0] Microphone (Realtek Audio)  (canais: 2, SR padrão: 44100 Hz)
  [1] Stereo Mix (Realtek Audio)  (canais: 2, SR padrão: 44100 Hz)

Digite o índice do dispositivo de entrada (Enter = padrão do sistema): 1

Iniciando captura... Pressione Ctrl+C para parar.

BEAT #0001  BPM:  128.0  LOW: 0.87  MID: 0.34  HIGH: 0.12
BEAT #0002  BPM:  128.0  LOW: 0.91  MID: 0.29  HIGH: 0.08 | ONSET
```

Pressione **Ctrl+C** para encerrar.

---

## Endereços OSC utilizados

| Chave (`config.py`) | Endereço OSC padrão | O que controla |
|---|---|---|
| `beat_tap` | `/composition/tempocontroller/tap` | Tap de beat no controlador de tempo |
| `bpm` | `/composition/bpm` | BPM da composição |
| `low` | `/composition/layers/1/video/opacity` | Opacidade da layer 1 (graves) |
| `mid` | `/composition/layers/2/video/opacity` | Opacidade da layer 2 (médios) |
| `high` | `/composition/layers/3/video/opacity` | Opacidade da layer 3 (agudos) |
| `onset` | `/composition/layers/1/effects/1/param/amount` | Intensidade de efeito no onset |

---

## Personalizando endereços OSC

Edite o dicionário `OSC_ADDRESSES` em `config.py`:

```python
OSC_ADDRESSES = {
    "beat_tap": "/composition/tempocontroller/tap",
    "bpm":      "/composition/bpm",
    "low":      "/composition/layers/1/video/opacity",
    "mid":      "/composition/layers/2/video/opacity",
    "high":     "/composition/layers/3/video/opacity",
    "onset":    "/composition/layers/1/effects/1/param/amount",
}
```

Você pode apontar qualquer chave para qualquer endereço OSC válido do Resolume, como:

- `/composition/layers/4/video/opacity` — opacidade de outra layer
- `/composition/layers/1/effects/2/param/amount` — outro efeito
- `/composition/selectedclip/video/opacity` — clip selecionado
- `/composition/decks/1/clips/3/connect` — acionar um clip específico

> **Dica:** Use o [TouchOSC Editor](https://hexler.net/touchosc) ou o **OSC Monitor** do Resolume para descobrir e testar endereços em tempo real.

---

## Ajuste fino

| Parâmetro (`config.py`) | Descrição |
|---|---|
| `SMOOTHING_ALPHA` | Suavização dos valores (0 = sem resposta, 1 = sem suavização) |
| `ONSET_THRESHOLD` | Sensibilidade do detector de onset (menor = mais sensível) |
| `BEAT_SILENCE_THRESHOLD` | Silêncio mínimo para descartar beat falso |
| `BUFFER_SIZE` | Tamanho do buffer em amostras (menor = menor latência) |

---

## Licença

MIT
