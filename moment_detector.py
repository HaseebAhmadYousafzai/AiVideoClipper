
import json
import re
import urllib.request
import urllib.error
from pathlib import Path


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

TRANSCRIPT_FILE = BASE_DIR / "output" / "transcript.txt"
OUTPUT_FILE = BASE_DIR / "output" / "moments.json"

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen3.5:4b"

NUM_MOMENTS = 5
MIN_CLIP_DURATION = 15
MAX_CLIP_DURATION = 60


# ==========================================
# LOAD TRANSCRIPT
# ==========================================

def load_transcript():

    if not TRANSCRIPT_FILE.exists():
        raise FileNotFoundError(
            f"Transcript not found: {TRANSCRIPT_FILE}"
        )

    transcript = TRANSCRIPT_FILE.read_text(
        encoding="utf-8"
    ).strip()

    if not transcript:
        raise ValueError("Transcript is empty.")

    print("Transcript loaded successfully!")

    return transcript


# ==========================================
# DETECT VIDEO DURATION
# ==========================================

def get_video_duration(transcript):

    pattern = (
        r"\[(\d{2}):(\d{2}):(\d{2}\.\d+)"
        r"\s*-->\s*"
        r"(\d{2}):(\d{2}):(\d{2}\.\d+)\]"
    )

    timestamps = re.findall(pattern, transcript)

    if not timestamps:
        raise ValueError(
            "Could not detect Whisper timestamps."
        )

    last_timestamp = timestamps[-1]

    hours = int(last_timestamp[3])
    minutes = int(last_timestamp[4])
    seconds = float(last_timestamp[5])

    return hours * 3600 + minutes * 60 + seconds


# ==========================================
# CREATE AI PROMPT
# ==========================================

def create_prompt(transcript, duration):

    return f"""
You are an expert short-form video editor.

Find the {NUM_MOMENTS} best moments for short-form videos.

VIDEO DURATION: {duration:.2f} seconds.

RULES:

1. Find the most engaging and interesting moments.
2. Each clip must be between 15 and 60 seconds.
3. Use timestamps from the transcript.
4. Start and end must be within video duration.
5. Prefer complete sentences and meaningful sections.
6. Prioritize strong hooks, motivation, emotions,
   surprising statements and valuable insights.
7. Do not invent content.
8. Do not explain your reasoning outside JSON.
9. Return ONLY valid JSON.

IMPORTANT:
The transcript timestamps are in this format:
[START TIME --> END TIME]

Return timestamps as numbers in seconds.

EXPECTED JSON:

{{
    "moments": [
        {{
            "start": 10.5,
            "end": 35.0,
            "title": "Interesting moment",
            "reason": "Powerful motivational statement"
        }}
    ]
}}

TRANSCRIPT:

{transcript}
"""


# ==========================================
# CALL OLLAMA
# ==========================================

def ask_ollama(prompt):

    print("\nAnalyzing transcript with Qwen...")

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "format": "json",
        "options": {
            "temperature": 0.2,
            "num_predict": 1500
        }
    }

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:

        with urllib.request.urlopen(
            request,
            timeout=600
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

            return result.get("response", "")

    except urllib.error.URLError as error:

        raise RuntimeError(
            f"Could not connect to Ollama: {error}"
        )


# ==========================================
# EXTRACT JSON
# ==========================================

def extract_json(response):

    try:

        return json.loads(response)

    except json.JSONDecodeError:

        match = re.search(
            r"\{.*\}",
            response,
            re.DOTALL
        )

        if not match:

            raise ValueError(
                "AI did not return valid JSON."
            )

        return json.loads(match.group())


# ==========================================
# VALIDATE MOMENTS
# ==========================================

def validate_moments(data, duration):

    moments = data.get("moments", [])

    valid_moments = []

    print("\n========== VALIDATION DEBUG ==========")

    print(f"AI returned {len(moments)} moments.")

    for index, moment in enumerate(moments, start=1):

        print(f"\nChecking moment {index}:")

        try:

            start = float(moment["start"])
            end = float(moment["end"])

            title = str(moment.get("title", "Untitled"))
            reason = str(moment.get("reason", ""))

            clip_duration = end - start

            print(f"Start: {start}")
            print(f"End: {end}")
            print(f"Duration: {clip_duration}")

            if start < 0:

                print("REJECTED: Negative start time.")
                continue

            if end > duration:

                print("REJECTED: End exceeds video duration.")
                continue

            if end <= start:

                print("REJECTED: End must be greater than start.")
                continue

            if clip_duration < MIN_CLIP_DURATION:

                print("REJECTED: Clip is shorter than 15 seconds.")
                continue

            if clip_duration > MAX_CLIP_DURATION:

                print("REJECTED: Clip is longer than 60 seconds.")
                continue

            valid_moments.append({
                "start": start,
                "end": end,
                "title": title,
                "reason": reason
            })

            print("ACCEPTED!")

        except (KeyError, TypeError, ValueError) as error:

            print(f"REJECTED: Invalid moment data: {error}")

    return valid_moments


# ==========================================
# SAVE JSON
# ==========================================

def save_moments(moments):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            {"moments": moments},
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nSaved {len(moments)} moments.")

    print(f"Output: {OUTPUT_FILE}")


# ==========================================
# MAIN
# ==========================================

def main():

    try:

        transcript = load_transcript()

        duration = get_video_duration(transcript)

        print(
            f"Detected duration: {duration:.2f} seconds"
        )

        prompt = create_prompt(
            transcript,
            duration
        )

        response = ask_ollama(prompt)

        # DEBUG 1: RAW AI RESPONSE

        print("\n========== RAW AI RESPONSE ==========")

        print(response)

        # PARSE JSON

        data = extract_json(response)

        # DEBUG 2: PARSED JSON

        print("\n========== PARSED AI JSON ==========")

        print(
            json.dumps(
                data,
                indent=4,
                ensure_ascii=False
            )
        )

        # VALIDATE

        moments = validate_moments(
            data,
            duration
        )

        # DEBUG 3: VALID MOMENTS

        print("\n========== VALID MOMENTS ==========")

        print(
            json.dumps(
                moments,
                indent=4,
                ensure_ascii=False
            )
        )

        if not moments:

            print("\nNo valid moments detected.")

            return

        # SAVE

        save_moments(moments)

        print("\nAnalysis completed successfully!")

    except Exception as error:

        print(f"\nERROR: {error}")


if __name__ == "__main__":
    main()
