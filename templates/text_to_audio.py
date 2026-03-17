
import os
import uuid
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs

# Resolve ELEVENLABS_API_KEY from several possible locations in this order:
# 1. local `.env` file in the repo root
# 2. top-level `config.py` (if present)
# 3. environment variable ELEVENLABS_API_KEY
ELEVENLABS_API_KEY = None


def _load_dotenv():
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    env_path = os.path.abspath(env_path)
    if not os.path.exists(env_path):
        return
    try:
        with open(env_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = val
    except Exception:
        pass


_load_dotenv()
try:
    from config import ELEVENLABS_API_KEY  # type: ignore
except Exception:
    ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY")

if not ELEVENLABS_API_KEY or not ELEVENLABS_API_KEY.strip():
    raise RuntimeError(
        "ELEVENLABS_API_KEY is not set. Add it to a local `config.py` or set the ELEVENLABS_API_KEY environment variable."
    )

elevenlabs = ElevenLabs(api_key=ELEVENLABS_API_KEY)


def text_to_speech_file(text: str,folder: str) -> str:
    response = elevenlabs.text_to_speech.convert(
        voice_id="pNInz6obpgDQGcFmaJgB", # Adam pre-made voice
        output_format="mp3_22050_32",
        text=text,
        model_id="eleven_turbo_v2_5", 
        voice_settings=VoiceSettings(
            stability=0.0,
            similarity_boost=1.0,
            style=0.0,
            use_speaker_boost=True,
            speed=1.0,
        ),
    )

    out_dir = os.path.join("user_uploads", folder)
    os.makedirs(out_dir, exist_ok=True)
    save_file_path = os.path.join(out_dir, "audio.mp3")

    with open(save_file_path, "wb") as f:
        # bytes/bytearray
        if isinstance(response, (bytes, bytearray)):
            f.write(response)
        else:
            read_fn = getattr(response, "read", None)
            data = None
            if callable(read_fn):
                try:
                    data = read_fn()
                except Exception:
                    data = None

            if data is not None:
                if isinstance(data, str):
                    data = data.encode("utf-8")
                elif not isinstance(data, (bytes, bytearray)):
                    data = None

                if data is not None:
                    f.write(data)
            else:
                for chunk in response:
                    if chunk:
                        if isinstance(chunk, str):
                            chunk = chunk.encode("utf-8")
                        f.write(chunk)

    print(f"{save_file_path}: A new audio file was saved successfully!")

    return save_file_path

if __name__ == "__main__":
    text_to_speech_file(
        "Hello, this is a test of the ElevenLabs text to speech API!",
        "static",
    )
