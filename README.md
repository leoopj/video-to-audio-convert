# video-to-audio-convert

App local: cole um link do YouTube e baixe o áudio em MP3.

## Instalação

1. Instale o **FFmpeg** e confira se está no PATH (`ffmpeg -version`)
   - Windows: `winget install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`
2. Instale as dependências Python:
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Rode:
   ```bash
   python app.py
   ```
4. Abra http://127.0.0.1:5000

## Estrutura

```
yt-mp3/
├── app.py           # backend Flask + yt-dlp
├── index.html       # interface
└── requirements.txt
```

## Dicas

- Se começar a falhar do nada, atualize o yt-dlp: `pip install -U yt-dlp` (o YouTube muda com frequência).
- Playlists são ignoradas de propósito (`noplaylist`); só o vídeo do link é convertido.
- Limite de duração: 1 hora (`MAX_DURATION_SECONDS` em `app.py`).
