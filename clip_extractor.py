
import json
import re
import subprocess
import shutil
from pathlib import Path


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DOWNLOAD_DIR = BASE_DIR / "downloads"
OUTPUT_DIR = BASE_DIR / "output"

JSON_FILE = OUTPUT_DIR / "moments.json"
CLIPS_DIR = OUTPUT_DIR / "clips"

FFMPEG = shutil.which("ffmpeg")


# ==========================================
# FIND DOWNLOADED VIDEO
# ==========================================

def find_video():

    if not DOWNLOAD_DIR.exists():
        raise FileNotFoundError(
            f"Downloads folder not found: {DOWNLOAD_DIR}"
        )

    videos = [
        file for file in DOWNLOAD_DIR.glob("*.mp4")
        if file.is_file()
    ]

    if not videos:
        raise FileNotFoundError(
            "No MP4 video found in downloads folder."
        )

    video = max(
        videos,
        key=lambda file: file.stat().st_mtime
    )

    print("\nVideo found successfully!")
    print(f"Video: {video.name}")

    return video


# ==========================================
# LOAD MOMENTS JSON
# ==========================================

def load_moments():

    if not JSON_FILE.exists():
        raise FileNotFoundError(
            f"Moments JSON not found: {JSON_FILE}"
        )

    with open(
        JSON_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    moments = data.get("moments", [])

    if not moments:
        raise ValueError(
            "No moments found in moments.json."
        )

    print(f"\nLoaded {len(moments)} moments.")

    return moments


# ==========================================
# CLEAN CLIP TITLE
# ==========================================

def clean_filename(title):

    title = re.sub(
        r'[<>:"/\\|?*\x00-\x1f]',
        "",
        str(title)
    )

    title = re.sub(
        r"\s+",
        "_",
        title.strip()
    )

    return title[:70] or "clip"


# ==========================================
# EXTRACT CLIP
# ==========================================

def extract_clip(video_file, moment, index):

    start = float(moment["start"])
    end = float(moment["end"])

    duration = end - start

    if start < 0 or duration <= 0:
        print(f"Skipping invalid moment {index}")
        return False

    title = clean_filename(
        moment.get("title", f"clip_{index}")
    )

    output_file = (
        CLIPS_DIR / f"{index:02d}_{title}.mp4"
    )

    print(f"\nExtracting clip {index}...")
    print(f"Title: {title}")
    print(f"Start: {start:.2f}s")
    print(f"End: {end:.2f}s")
    print(f"Duration: {duration:.2f}s")

    command = [
        FFMPEG,
        "-y",
        "-ss", str(start),
        "-i", str(video_file),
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

    try:

        result = subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace"
        )

        print(
            f"Successfully created: {output_file.name}"
        )

        return True

    except subprocess.CalledProcessError as error:

        print(f"Failed to extract clip {index}.")

        print("\nFFmpeg error:")
        print(error.stderr[-2000:])

        return False


# ==========================================
# MAIN
# ==========================================

def main():

    print("================================")
    print("       AI VIDEO CLIPPER")
    print("================================")

    try:

        if not FFMPEG:
            raise RuntimeError(
                "FFmpeg not found in PATH."
            )

        video_file = find_video()

        moments = load_moments()

        CLIPS_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        print("\nStarting clip extraction...")

        successful = 0

        for index, moment in enumerate(
            moments,
            start=1
        ):

            if extract_clip(
                video_file,
                moment,
                index
            ):
                successful += 1

        print("\n================================")
        print("       EXTRACTION COMPLETE")
        print("================================")

        print(f"Total moments: {len(moments)}")
        print(f"Successful clips: {successful}")
        print(f"Failed clips: {len(moments) - successful}")

        print(f"\nClips saved in: {CLIPS_DIR}")

    except Exception as error:

        print(f"\nERROR: {error}")


if __name__ == "__main__":
    main()
