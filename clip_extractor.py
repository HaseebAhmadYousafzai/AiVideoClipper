
import json
import subprocess
from pathlib import Path
import re

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

JSON_FILE = BASE_DIR / "output" / "moments.json"
OUTPUT_DIR = BASE_DIR / "output" / "clips"

# Put your downloaded video here:
VIDEO_FILE = BASE_DIR / "output" / "input.mp4"

FFMPEG = "ffmpeg"

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def clean_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', "", name)
    return name.strip().replace(" ", "_")


# ==========================================
# EXTRACT CLIPS
# ==========================================

def extract_clips():

    if not JSON_FILE.exists():
        raise FileNotFoundError(f"JSON not found: {JSON_FILE}")

    if not VIDEO_FILE.exists():
        raise FileNotFoundError(
            f"Video not found: {VIDEO_FILE}\n"
            "Place your downloaded video in output and name it input.mp4"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(JSON_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    clips = data.get("clips", [])

    if not clips:
        print("No clips found in JSON.")
        return

    for index, clip in enumerate(clips, start=1):

        start = float(clip["start_seconds"])
        end = float(clip["end_seconds"])

        if start < 0 or end <= start:
            print(f"Skipping invalid clip {index}")
            continue

        duration = end - start

        title = clean_filename(clip.get("title", f"clip_{index}"))

        output_file = OUTPUT_DIR / f"{index:02d}_{title}.mp4"

        command = [
            FFMPEG,
            "-y",
            "-i", str(VIDEO_FILE),
            "-ss", str(start),
            "-t", str(duration),
            "-map", "0:v:0",
            "-map", "0:a?",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "18",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(output_file)
        ]

        print(f"\nExtracting clip {index}: {title}")
        print(f"Start: {start}s | End: {end}s")

        subprocess.run(command, check=True)

        print(f"Saved: {output_file}")

    print("\nAll clips extracted successfully!")


if __name__ == "__main__":
    extract_clips()
