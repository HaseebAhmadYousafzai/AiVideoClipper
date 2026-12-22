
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


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def timestamp_to_seconds(timestamp):

    hours, minutes, seconds = timestamp.split(":")

    return (
        int(hours) * 3600
        + int(minutes) * 60
        + float(seconds)
    )


def extract_json(text):

    """Extract JSON if the model includes extra text."""

    text = text.strip()

    # Remove markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return json.loads(text)


# ==========================================
# STEP 1: READ TRANSCRIPT
# ==========================================

if not TRANSCRIPT_FILE.exists():
    raise FileNotFoundError(
        f"Transcript not found: {TRANSCRIPT_FILE}"
    )

transcript = TRANSCRIPT_FILE.read_text(encoding="utf-8")

if not transcript.strip():
    raise ValueError("Transcript is empty!")

print("Transcript loaded successfully!")


# ==========================================
# STEP 2: FIND VIDEO DURATION
# ==========================================

timestamps = re.findall(
    r"\[(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*"
    r"(\d{2}:\d{2}:\d{2}\.\d{3})\]",
    transcript
)

if not timestamps:
    raise ValueError(
        "Could not find timestamps in transcript!"
    )

video_duration = max(
    timestamp_to_seconds(end)
    for start, end in timestamps
)

print(f"Detected duration: {video_duration:.2f} seconds")


# ==========================================
# STEP 3: PREPARE AI PROMPT
# ==========================================

prompt = f"""
You are an expert YouTube Shorts content editor.

Analyze this motivational video transcript.

Identify the most engaging moments that could become
standalone short video clips.

Look for:

1. Powerful motivational messages.
2. Emotional statements.
3. Interesting life lessons.
4. Strong hooks.
5. Surprising or thought-provoking statements.
6. Moments that make viewers want to keep watching.

Avoid:

- Boring introductions.
- Repeated statements.
- Incomplete thoughts.
- Sections without meaningful content.

VIDEO DURATION: {video_duration:.2f} seconds.

CLIP REQUIREMENTS:

- Select a maximum of 3 clips.
- Prefer clips between 20 and 60 seconds.
- Each clip should make sense independently.
- Use timestamps from the transcript.
- Never select timestamps outside the video duration.
- Do not invent speech or content.
- If the video is too short, select shorter clips.
- Return fewer clips if there are not enough good moments.

Return ONLY valid JSON in this exact structure:

{{
    "clips": [
        {{
            "start_seconds": 20.0,
            "end_seconds": 55.0,
            "title": "The Power of Discipline",
            "hook": "A powerful opening statement",
            "reason": "Explains why this moment is engaging"
        }}
    ]
}}

TRANSCRIPT:

{transcript}
"""


# ==========================================
# STEP 4: SEND REQUEST TO OLLAMA
# ==========================================

print("\nAsking local AI to find interesting moments...")

payload = {
    "model": MODEL,
    "prompt": prompt,
    "stream": False,
    "think": False,
    "format": "json",
    "options": {
        "temperature": 0.2,
        "num_predict": 1200
    }
}

request_data = json.dumps(payload).encode("utf-8")

request = urllib.request.Request(
    OLLAMA_URL,
    data=request_data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:

    with urllib.request.urlopen(
        request,
        timeout=600
    ) as response:

        raw_response = response.read().decode("utf-8")

    # Parse Ollama's outer JSON response
    result = json.loads(raw_response)

    print("\n========== OLLAMA DEBUG ==========")

    print("Response keys:", list(result.keys()))

    print(
        "AI response:",
        repr(result.get("response"))
    )

    print(
        "Thinking:",
        repr(result.get("thinking"))
    )

    print("Done:", result.get("done"))

    print("Done reason:", result.get("done_reason"))

    print("==================================\n")

    ai_response = result.get("response", "").strip()

    if not ai_response:

        raise RuntimeError(
            "Ollama returned an empty response. "
            "Check the debug information above."
        )

    print("AI analysis completed!")

except urllib.error.URLError as error:

    raise RuntimeError(
        "Could not connect to Ollama. "
        "Make sure Ollama is running."
    ) from error

except json.JSONDecodeError as error:

    raise RuntimeError(
        f"Ollama returned invalid outer JSON: {error}"
    ) from error


# ==========================================
# STEP 5: PARSE AI RESPONSE
# ==========================================

try:

    data = extract_json(ai_response)

except json.JSONDecodeError as error:

    print("\nAI returned invalid JSON:")
    print(repr(ai_response))

    raise RuntimeError(
        f"Could not parse AI response: {error}"
    ) from error


# ==========================================
# STEP 6: VALIDATE CLIPS
# ==========================================

clips = data.get("clips", [])

if not isinstance(clips, list):

    raise ValueError(
        "AI returned an invalid clips list!"
    )

valid_clips = []

for clip in clips:

    try:

        start = float(clip["start_seconds"])
        end = float(clip["end_seconds"])

        if start < 0 or end <= start:
            continue

        if end > video_duration:
            continue

        title = str(clip["title"]).strip()
        hook = str(clip["hook"]).strip()
        reason = str(clip["reason"]).strip()

        if not title or not hook or not reason:
            continue

        valid_clips.append({
            "start_seconds": start,
            "end_seconds": end,
            "duration": round(end - start, 2),
            "title": title,
            "hook": hook,
            "reason": reason
        })

    except (KeyError, TypeError, ValueError):

        continue


if not valid_clips:

    raise RuntimeError(
        "AI did not identify any valid clips. "
        "Check the transcript and AI response."
    )


# ==========================================
# STEP 7: SAVE RESULTS
# ==========================================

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
        {"clips": valid_clips},
        file,
        indent=4,
        ensure_ascii=False
    )


# ==========================================
# STEP 8: DISPLAY RESULTS
# ==========================================

print("\n====================================")
print("       BEST MOMENTS IDENTIFIED")
print("====================================")

for index, clip in enumerate(valid_clips, start=1):

    print(f"\nCLIP {index}: {clip['title']}")

    print(
        f"Start: {clip['start_seconds']:.2f}s"
    )

    print(
        f"End: {clip['end_seconds']:.2f}s"
    )

    print(
        f"Duration: {clip['duration']} seconds"
    )

    print(f"Hook: {clip['hook']}")

    print(f"Reason: {clip['reason']}")


print("\nSaved results:", OUTPUT_FILE)

print("\nMoment detection completed!")
