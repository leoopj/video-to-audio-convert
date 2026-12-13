"""
YT → MP3: app local que recebe um link do YouTube e devolve o áudio em MP3.

Requisitos: Python 3.9+, FFmpeg no PATH, `pip install -r requirements.txt`
Uso:        python app.py  →  abra http://127.0.0.1:5000
"""
import os
import re
import shutil
import tempfile
from urllib.parse import urlparse

from flask import Flask, after_this_request, jsonify, request, send_file, send_from_directory
import yt_dlp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_DURATION_SECONDS = 60 * 60  # limite de 1h por vídeo
ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}
VALID_BITRATES = {"128", "192", "256", "320"}

app = Flask(__name__)


def is_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and parsed.hostname in ALLOWED_HOSTS


def safe_filename(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|]+', "", name).strip()
    return (name or "audio")[:150]


@app.get("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.post("/api/convert")
def convert():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    bitrate = str(data.get("bitrate") or "320")

    if not is_youtube_url(url):
        return jsonify(error="Informe um link válido do YouTube."), 400
    if bitrate not in VALID_BITRATES:
        bitrate = "320"

    workdir = tempfile.mkdtemp(prefix="ytmp3_")

    @after_this_request
    def cleanup(response):
        # Remove os arquivos temporários depois de enviar a resposta
        response.call_on_close(lambda: shutil.rmtree(workdir, ignore_errors=True))
        return response

    base_opts = {"quiet": True, "no_warnings": True, "noplaylist": True}

    try:
        # 1) Checa metadados antes de baixar (duração, título)
        with yt_dlp.YoutubeDL(base_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        if info.get("is_live"):
            return jsonify(error="Transmissões ao vivo não são suportadas."), 400
        if (info.get("duration") or 0) > MAX_DURATION_SECONDS:
            return jsonify(error="Vídeo longo demais (limite de 1 hora)."), 400

        # 2) Baixa o melhor áudio disponível e converte para MP3
        opts = {
            **base_opts,
            "format": "bestaudio/best",
            "outtmpl": os.path.join(workdir, "%(id)s.%(ext)s"),
            "postprocessors": [
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": bitrate},
                {"key": "FFmpegMetadata", "add_metadata": True},
            ],
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])

        mp3_path = os.path.join(workdir, f"{info['id']}.mp3")
        if not os.path.exists(mp3_path):
            return jsonify(error="Falha na conversão. O FFmpeg está instalado?"), 500

        return send_file(
            mp3_path,
            mimetype="audio/mpeg",
            as_attachment=True,
            download_name=f"{safe_filename(info.get('title', 'audio'))}.mp3",
        )
    except yt_dlp.utils.DownloadError as e:
        msg = str(e).replace("ERROR: ", "")
        return jsonify(error=f"Não foi possível processar o vídeo: {msg}"), 400
    except Exception as e:  # noqa: BLE001
        app.logger.exception("Erro inesperado")
        return jsonify(error=f"Erro inesperado: {e}"), 500


if __name__ == "__main__":
    # Roda só na sua máquina (127.0.0.1)
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
