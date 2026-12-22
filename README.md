![AI Video Clipper](assets/banner.png)
# AI Video Clipper

**Turn long-form videos into engaging short clips using AI.**

AI Video Clipper is a Python-based tool designed to automatically identify interesting moments in long-form videos using speech transcription and local AI analysis.

## Features

- **Video Downloading:** Download video and audio using yt-dlp.
- **Speech Recognition:** Generate transcripts using Faster-Whisper.
- **AI Moment Detection:** Analyze transcripts using a locally running LLM through Ollama.
- **Automatic Clip Extraction:** Extract selected moments using FFmpeg.
- **Local Processing:** Run AI analysis locally without relying on paid AI APIs.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| Faster-Whisper | Speech-to-text |
| Ollama | Local AI inference |
| Qwen | Transcript analysis |
| FFmpeg | Audio/video processing |
| yt-dlp | Video downloading |

## Project Workflow

1. Download a video.
2. Extract and transcribe its audio.
3. Analyze the transcript using a local AI model.
4. Identify interesting moments.
5. Extract selected video clips.

## Requirements

- Python
- FFmpeg
- Ollama
- Faster-Whisper
- yt-dlp

## Getting Started

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/AiVideoClipper.git
cd AiVideoClipper
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install and start Ollama, then pull the model:

```bash
ollama pull qwen3.5:4b
```

Run the application:

```bash
python main.py
```

*Note: Update the execution instructions if your final entry point or model configuration differs.*

## Project Status

Currently under active development.

## Future Improvements

- Automatic subtitle generation and embedding.
- Improved AI moment ranking.
- Batch video processing.
- User-friendly interface.
- Customizable clip duration.

## License

MIT License (if adopted).
