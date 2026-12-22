
import os
import sys
from pathlib import Path

# Register NVIDIA CUDA DLL directories
nvidia_path = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"

dll_handles = []

for dll_dir in nvidia_path.glob("*/bin"):
    if dll_dir.is_dir():
        dll_handles.append(os.add_dll_directory(str(dll_dir)))
        os.environ["PATH"] = str(dll_dir) + os.pathsep + os.environ["PATH"]

# Import Faster-Whisper
from faster_whisper import WhisperModel, BatchedInferencePipeline

# Load model on GPU
model = WhisperModel(
    "small",
    device="cuda",
    compute_type="float16"
)

# Enable batched inference
batched_model = BatchedInferencePipeline(model=model)

# Transcribe audio
segments, info = batched_model.transcribe(
    "sample.mp3",
    batch_size=8
)

print("Detected language:", info.language)

for segment in segments:
    print(f"[{segment.start:.2f}s - {segment.end:.2f}s] {segment.text}")
