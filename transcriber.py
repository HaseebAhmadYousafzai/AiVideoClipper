
import os
import sys
import sysconfig
import subprocess
import shutil
from pathlib import Path

# ==========================================================
# STEP 1: REGISTER NVIDIA CUDA DLL DIRECTORIES
# IMPORTANT: This must happen BEFORE importing faster_whisper
# ==========================================================

site_packages = Path(sysconfig.get_paths()["purelib"])
nvidia_dir = site_packages / "nvidia"

dll_handles = []

if nvidia_dir.exists():
    for directory in nvidia_dir.glob("*/bin"):
        if directory.is_dir():
            os.environ["PATH"] = (
                str(directory) + os.pathsep + os.environ.get("PATH", "")
            )

            dll_handles.append(
                os.add_dll_directory(str(directory))
            )

print("CUDA DLL directories registered!")


# ==========================================================
# STEP 2: IMPORT LIBRARIES
# ==========================================================

from faster_whisper import WhisperModel
import ctranslate2


# ==========================================================
# STEP 3: PROJECT DIRECTORIES
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

audio_path = OUTPUT_DIR / "audio.wav"

transcript_txt = OUTPUT_DIR / "transcript.txt"
transcript_srt = OUTPUT_DIR / "transcript.srt"


# ==========================================================
# STEP 4: GET VIDEO PATH
# ==========================================================

video_input = input("\nEnter video path: ").strip().strip('"')

video_path = Path(video_input).expanduser()

if not video_path.is_absolute():
    video_path = BASE_DIR / video_path

if not video_path.exists():
    print("\nERROR: Video file not found!")
    sys.exit(1)

print(f"\nSelected video: {video_path}")


# ==========================================================
# STEP 5: CHECK FFMPEG
# ==========================================================

if shutil.which("ffmpeg") is None:
    print("\nERROR: FFmpeg not found in PATH!")
    sys.exit(1)


# ==========================================================
# STEP 6: EXTRACT AUDIO USING FFMPEG
# ==========================================================

print("\nExtracting audio from video...")

ffmpeg_command = [
    "ffmpeg",
    "-y",
    "-i", str(video_path),
    "-vn",
    "-ac", "1",
    "-ar", "16000",
    "-c:a", "pcm_s16le",
    str(audio_path)
]

try:
    subprocess.run(
        ffmpeg_command,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True
    )

    print("Audio extracted successfully!")

except subprocess.CalledProcessError as e:
    print("\nFFmpeg audio extraction failed:")
    print(e.stderr)
    sys.exit(1)


# ==========================================================
# STEP 7: LOAD FASTER-WHISPER MODEL
# ==========================================================

print("\nLoading Faster-Whisper model...")

model_size = "small"

gpu_available = False

try:
    gpu_count = ctranslate2.get_cuda_device_count()

    if gpu_count > 0:
        gpu_available = True
        print("Using NVIDIA GPU")

except Exception as e:
    print("CUDA detection failed:", e)


# ==========================================================
# STEP 8: INITIALIZE MODEL
# ==========================================================

if gpu_available:

    try:
        model = WhisperModel(
            model_size,
            device="cuda",
            compute_type="float16"
        )

        print("GPU model loaded successfully!")

    except Exception as e:
        print("\nGPU initialization failed:", e)
        print("Falling back to CPU...")

        gpu_available = False


if not gpu_available:

    try:
        model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8"
        )

        print("Using CPU")

    except Exception as e:
        print("\nModel initialization failed:", e)
        sys.exit(1)


# ==========================================================
# STEP 9: TRANSCRIBE VIDEO
# ==========================================================

def transcribe(model):

    print("\nTranscribing video...")

    segments, info = model.transcribe(
        str(audio_path),
        beam_size=5,
        vad_filter=True
    )

    # Process all segments
    segments = list(segments)

    print("\nTranscription completed!")
    print("Detected language:", info.language)
    print("Language probability:", round(info.language_probability, 3))

    return segments


try:
    segments = transcribe(model)

except Exception as e:

    if gpu_available:

        print("\nGPU transcription failed:", e)
        print("\nRetrying transcription using CPU...")

        try:
            model = WhisperModel(
                model_size,
                device="cpu",
                compute_type="int8"
            )

            segments = transcribe(model)

        except Exception as cpu_error:
            print("\nCPU transcription also failed:", cpu_error)
            sys.exit(1)

    else:
        print("\nTranscription failed:", e)
        sys.exit(1)


# ==========================================================
# STEP 10: FORMAT TIMESTAMPS
# ==========================================================

def format_timestamp(seconds, srt=False):

    milliseconds = int(seconds * 1000)

    hours = milliseconds // 3600000
    minutes = (milliseconds % 3600000) // 60000
    seconds_part = (milliseconds % 60000) // 1000
    milliseconds_part = milliseconds % 1000

    separator = "," if srt else "."

    return (
        f"{hours:02d}:"
        f"{minutes:02d}:"
        f"{seconds_part:02d}"
        f"{separator}"
        f"{milliseconds_part:03d}"
    )


# ==========================================================
# STEP 11: GENERATE TXT AND SRT FILES
# ==========================================================

print("\nGenerating transcript files...")

txt_content = []
srt_content = []

for index, segment in enumerate(segments, start=1):

    start = format_timestamp(segment.start)
    end = format_timestamp(segment.end)

    start_srt = format_timestamp(segment.start, srt=True)
    end_srt = format_timestamp(segment.end, srt=True)

    text = segment.text.strip()

    # TXT format
    txt_content.append(
        f"[{start} --> {end}] {text}"
    )

    # SRT format
    srt_content.append(
        f"{index}\n"
        f"{start_srt} --> {end_srt}\n"
        f"{text}\n"
    )


# ==========================================================
# STEP 12: SAVE OUTPUT FILES
# ==========================================================

with open(transcript_txt, "w", encoding="utf-8") as file:
    file.write("\n".join(txt_content))

with open(transcript_srt, "w", encoding="utf-8") as file:
    file.write("\n".join(srt_content))


# ==========================================================
# STEP 13: COMPLETION
# ==========================================================

print("\n======================================")
print("       TRANSCRIPTION COMPLETED!")
print("======================================")

print(f"\nTXT transcript: {transcript_txt}")
print(f"SRT subtitles:  {transcript_srt}")

print(f"\nTotal segments: {len(segments)}")

print("\nYour files are ready!")
