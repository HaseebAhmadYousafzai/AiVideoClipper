
import sys
import shutil
import subprocess
from pathlib import Path


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DOWNLOAD_DIR = BASE_DIR / "downloads"
OUTPUT_DIR = BASE_DIR / "output"
CLIPS_DIR = OUTPUT_DIR / "clips"

DOWNLOADER = BASE_DIR / "downloader.py"
TRANSCRIBER = BASE_DIR / "transcriber.py"
MOMENT_DETECTOR = BASE_DIR / "moment_detector.py"
CLIP_EXTRACTOR = BASE_DIR / "clip_extractor.py"

VIDEO_FILE = OUTPUT_DIR / "input.mp4"


# ==========================================
# RUN EXISTING PYTHON SCRIPTS
# ==========================================

def run_script(script, user_input=None):

    command = [
        sys.executable,
        str(script)
    ]

    subprocess.run(
        command,
        cwd=BASE_DIR,
        input=user_input,
        text=True,
        check=True
    )


# ==========================================
# FIND DOWNLOADED VIDEO
# ==========================================

def find_downloaded_video(previous_files):

    videos = list(DOWNLOAD_DIR.rglob("*.mp4"))

    new_videos = []

    for video in videos:

        if not video.is_file():
            continue

        previous_time = previous_files.get(video)

        if previous_time is None:
            new_videos.append(video)

        elif video.stat().st_mtime_ns != previous_time:
            new_videos.append(video)

    if not new_videos:

        raise FileNotFoundError(
            "No newly downloaded MP4 video found!"
        )

    return max(
        new_videos,
        key=lambda video: video.stat().st_mtime_ns
    )


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    print("\n====================================")
    print("       AI VIDEO CLIPPER")
    print("====================================")

    # Create required directories

    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    # Check scripts

    scripts = [
        DOWNLOADER,
        TRANSCRIBER,
        MOMENT_DETECTOR,
        CLIP_EXTRACTOR
    ]

    for script in scripts:

        if not script.exists():

            raise FileNotFoundError(
                f"Required script missing: {script.name}"
            )

    # STEP 1: GET VIDEO URL

    video_url = input(
        "\nEnter YouTube video URL: "
    ).strip()

    if not video_url:
        raise ValueError("YouTube URL cannot be empty!")

    # Record existing downloads

    previous_files = {
        video: video.stat().st_mtime_ns
        for video in DOWNLOAD_DIR.rglob("*.mp4")
        if video.is_file()
    }

    # STEP 2: DOWNLOAD VIDEO

    print("\n====================================")
    print("STEP 1: DOWNLOADING VIDEO")
    print("====================================\n")

    run_script(
        DOWNLOADER,
        user_input=video_url + "\n"
    )

    downloaded_video = find_downloaded_video(
        previous_files
    )

    print("\nDownloaded video:", downloaded_video.name)

    # Copy video to standard output location

    shutil.copy2(
        downloaded_video,
        VIDEO_FILE
    )

    print("Video prepared:", VIDEO_FILE)

    # STEP 3: TRANSCRIPTION

    print("\n====================================")
    print("STEP 2: WHISPER TRANSCRIPTION")
    print("====================================\n")

    run_script(
        TRANSCRIBER,
        user_input=str(VIDEO_FILE) + "\n"
    )

    # STEP 4: MOMENT DETECTION

    print("\n====================================")
    print("STEP 3: AI MOMENT DETECTION")
    print("====================================\n")

    run_script(MOMENT_DETECTOR)

    # STEP 5: CLIP EXTRACTION

    print("\n====================================")
    print("STEP 4: EXTRACTING CLIPS")
    print("====================================\n")

    run_script(CLIP_EXTRACTOR)

    # COMPLETION

    print("\n====================================")
    print("       PROJECT COMPLETED!")
    print("====================================")

    print("\nYour clips are saved in:")

    print(CLIPS_DIR)

    print("\n====================================")


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:

        print("\n\nProcess cancelled by user.")

    except subprocess.CalledProcessError as error:

        print(
            f"\nA script failed: {error.cmd[-1]}"
        )

        print(
            f"Exit code: {error.returncode}"
        )

    except Exception as error:

        print(f"\nERROR: {error}")
