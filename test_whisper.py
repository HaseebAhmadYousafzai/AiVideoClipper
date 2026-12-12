
from faster_whisper import WhisperModel

# Load Whisper model
model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)

# Transcribe audio
segments, info = model.transcribe("sample.mp3")

print("Detected language:", info.language)

for segment in segments:
    print(f"[{segment.start:.2f}s - {segment.end:.2f}s] {segment.text}")

# this model is from hugging face 
#we will use API instead  of local model due to performance issues and speed.