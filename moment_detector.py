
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

MAX_CLIPS = 3
MIN_CLIP_DURATION = 20
MAX_CLIP_DURATION = 60


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def extract_json(text):

    """Extract JSON returned by the AI."""

    text = text.strip()

    text = re.sub(
        r"^```(?:json)?\s*",
        "",
        text
    )

    text = re.sub(
        r"\s*```$",
        "",
        text
    )

    return json.loads(text)


def timestamps_to_seconds(transcript):

    """
    Read Whisper timestamps.

    Example:
    [2.29s - 41.95s] Hello world
    """

    timestamps = re.findall(
        r"\[(\d+(?:\.\d+)?)s\s*-\s*(\d+(?:\.\d+)?)s\]",
        transcript
    )

    if not timestamps:

        raise ValueError(
            "Could not find timestamps in transcript!"
        )

    video_duration = max(
        float(end)
        for start, end in timestamps
    )

    return timestamps, video_duration


# ==========================================
# STEP 1: READ LATEST TRANSCRIPT
# ==========================================

if not TRANSCRIPT_FILE.exists():

    raise FileNotFoundError(
        f"Transcript not found: {TRANSCRIPT_FILE}"
    )

transcript = TRANSCRIPT_FILE.read_text(
    encoding="utf-8"
)

if not transcript.strip():

    raise ValueError("Transcript is empty!")

print("\nTranscript loaded successfully!")


# ==========================================
# STEP 2: DETECT VIDEO DURATION
# ==========================================

timestamps, video_duration = timestamps_to_seconds(
    transcript
)

print(
    f"Detected duration: {video_duration:.2f} seconds"
)

print(
    f"Transcript segments: {len(timestamps)}"
)


# ==========================================
# STEP 3: PREPARE AI PROMPT
# ==========================================

prompt = f"""
You are an expert YouTube Shorts content editor.

Analyze the following motivational video transcript.

Your job is to find the BEST moments that can become
independent YouTube Shorts.

LOOK FOR:

1. Powerful motivational messages.
2. Emotional statements.
3. Interesting life lessons.
4. Strong opening hooks.
5. Surprising statements.
6. Statements that grab viewer attention.
7. Moments with a strong conclusion.

AVOID:

1. Boring introductions.
2. Repeated statements.
3. Incomplete thoughts.
4. Uninteresting conversations.
5. Clips that make no sense independently.

VIDEO DURATION: {video_duration:.2f} seconds.

CLIP REQUIREMENTS:

1. Select a maximum of {MAX_CLIPS} clips.
2. Prefer clips between {MIN_CLIP_DURATION} and
   {MAX_CLIP_DURATION} seconds.
3. Each clip must make sense independently.
4. Use timestamps from the transcript.
5. Never invent timestamps.
6. Never invent speech or content.
7. Never select timestamps outside the video.
8. Avoid selecting overlapping clips.
9. Start clips at natural sentence boundaries.
10. End clips after complete thoughts.
11. Return fewer clips if there aren't enough good moments.
12. Select the most engaging moments, not just the first moments.

IMPORTANT:

The transcript timestamps are in seconds.

Return ONLY valid JSON in this exact structure:

{{
    "clips": [
        {{
            "start_seconds": 2.29,
            "end_seconds": 41.95,
            "title": "The Power of Discipline",
            "hook": "What's stopping you?",
            "reason": "A powerful motivational message about overcoming excuses."
        }}
    ]
}}

TRANSCRIPT:

{transcript}
"""


# ==========================================
# STEP 4: SEND REQUEST TO OLLAMA
# ==========================================

print("\nAsking Qwen AI to find interesting moments...")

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

        raw_response = response.read().decode("utf-8")

    result = json.loads(raw_response)

    print("\n========== OLLAMA DEBUG ==========")

    print("Model:", MODEL)

    print("Done:", result.get("done"))

    print("Done reason:", result.get("done_reason"))

    print("==================================")

    ai_response = result.get(
        "response",
        ""
    ).strip()

    if not ai_response:

        raise RuntimeError(
            "Ollama returned an empty response!"
        )

    print("\nAI analysis completed!")

except urllib.error.URLError as error:

    raise RuntimeError(
        "Could not connect to Ollama. "
        "Make sure Ollama is running."
    ) from error

except json.JSONDecodeError as error:

    raise RuntimeError(
        f"Invalid Ollama response: {error}"
    ) from error


# ==========================================
# STEP 5: PARSE AI RESPONSE
# ==========================================

print("\nParsing AI response...")

try:

    data = extract_json(ai_response)

except json.JSONDecodeError as error:

    print("\nAI returned invalid JSON:")

    print(ai_response)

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

        duration = end - start

        # Check timestamps

        if start < 0 or end <= start:
            print("Skipping invalid timestamps.")
            continue

        if end > video_duration:
            print("Skipping clip outside video duration.")
            continue

        # Check clip duration

        if duration < MIN_CLIP_DURATION:
            print("Skipping clip: too short.")
            continue

        if duration > MAX_CLIP_DURATION:
            print("Skipping clip: too long.")
            continue

        # Read text fields

        title = str(clip["title"]).strip()

        hook = str(clip["hook"]).strip()

        reason = str(clip["reason"]).strip()

        if not title or not hook or not reason:
            continue

        valid_clips.append({

            "start_seconds": start,

            "end_seconds": end,

            "duration": round(duration, 2),

            "title": title,

            "hook": hook,

            "reason": reason

        })

    except (KeyError, TypeError, ValueError):

        print("Skipping malformed clip.")

        continue


# ==========================================
# STEP 7: REMOVE OVERLAPPING CLIPS
# ==========================================

valid_clips.sort(
    key=lambda clip: clip["start_seconds"]
)

non_overlapping_clips = []

for clip in valid_clips:

    overlaps = any(

        clip["start_seconds"] < existing["end_seconds"]
        and clip["end_seconds"] > existing["start_seconds"]

        for existing in non_overlapping_clips

    )

    if not overlaps:

        non_overlapping_clips.append(clip)

    else:

        print(
            f"Skipping overlapping clip: {clip['title']}"
        )


valid_clips = non_overlapping_clips[:MAX_CLIPS]


# ==========================================
# STEP 8: SAVE RESULTS
# ==========================================

if not valid_clips:

    raise RuntimeError(
        "No valid clips detected! "
        "Check the transcript and AI response."
    )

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

        {
            "clips": valid_clips
        },

        file,

        indent=4,

        ensure_ascii=False
    )


# ==========================================
# STEP 9: DISPLAY RESULTS
# ==========================================

print("\n====================================")

print("       BEST MOMENTS IDENTIFIED")

print("====================================")

for index, clip in enumerate(
    valid_clips,
    start=1
):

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


print("\n====================================")

print("Saved results:", OUTPUT_FILE)

print("\nMoment detection completed!")
