
import os
import sys
from pathlib import Path

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "output"

# Supported audio formats
AUDIO_EXTENSIONS = [".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"]

TRANSCRIPT_FILE = OUTPUT_DIR / "transcript.txt"
SRT_FILE = OUTPUT_DIR / "transcript.srt"

# ==========================================
# NVIDIA CUDA DLL CONFIGURATION
# ==========================================

nvidia_path = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"

dll_handles = []

for dll_dir in nvidia_path.glob("*/bin"):
    if dll_dir.is_dir():
        dll_handles.append(os.add_dll_directory(str(dll_dir)))
        os.environ["PATH"] = str(dll_dir) + os.pathsep + os.environ["PATH"]

# ==========================================
# IMPORT FASTER-WHISPER
# ==========================================

from faster_whisper import WhisperModel, BatchedInferencePipeline

# ==========================================
# LOAD MODEL
# ==========================================

print("Loading Whisper model on GPU...")

model = WhisperModel(
    "small",
    device="cuda",
    compute_type="float16"
)

batched_model = BatchedInferencePipeline(model=model)

# ==========================================
# FIND LATEST AUDIO
# ==========================================

audio_files = [
    file
    for file in OUTPUT_DIR.iterdir()
    if file.is_file() and file.suffix.lower() in AUDIO_EXTENSIONS
]

if not audio_files:
    raise FileNotFoundError(
        f"No audio files found inside {OUTPUT_DIR}"
    )

audio_file = max(audio_files, key=lambda f: f.stat().st_mtime)

print(f"\nSelected audio: {audio_file.name}")

# ==========================================
# TRANSCRIBE AUDIO
# ==========================================

print("\nStarting transcription...")

segments, info = batched_model.transcribe(
    str(audio_file),
    batch_size=8,
    vad_filter=True
)

print("Detected language:", info.language)

# ==========================================
# SAVE TRANSCRIPT AND SUBTITLES
# ==========================================

def format_timestamp(seconds):

    milliseconds = int(seconds * 1000)

    hours = milliseconds // 3600000
    minutes = (milliseconds % 3600000) // 60000
    seconds = (milliseconds % 60000) // 1000
    milliseconds = milliseconds % 1000

    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


with open(TRANSCRIPT_FILE, "w", encoding="utf-8") as txt_file, \
     open(SRT_FILE, "w", encoding="utf-8") as srt_file:

    for index, segment in enumerate(segments, start=1):

        text = segment.text.strip()

        print(
            f"[{segment.start:.2f}s - {segment.end:.2f}s] {text}"
        )

        txt_file.write(
            f"[{segment.start:.2f}s - {segment.end:.2f}s] {text}\n"
        )

        srt_file.write(f"{index}\n")

        srt_file.write(
            f"{format_timestamp(segment.start)} --> "
            f"{format_timestamp(segment.end)}\n"
        )

        srt_file.write(f"{text}\n\n")


print("\nTranscription completed!")
print(f"Transcript saved: {TRANSCRIPT_FILE}")
print(f"Subtitles saved: {SRT_FILE}")
