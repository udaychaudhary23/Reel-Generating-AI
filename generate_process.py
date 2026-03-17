# this file looks for new folders inside user uploads and converts them to reel if they are not already converted
import os
import shutil
import subprocess
import time
from templates.text_to_audio import text_to_speech_file

USER_UPLOADS_DIR = "user_uploads"
REELS_DIR = os.path.join("static", "reels")
DONE_FILE = "done.txt"

IMAGE_EXTS = {".png", ".jpg", ".jpeg"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".avi"}


def _ensure_done_file():
    if not os.path.exists(DONE_FILE):
        with open(DONE_FILE, "w") as f:
            f.write("")


def _read_done():
    _ensure_done_file()
    with open(DONE_FILE, "r") as f:
        return [line.strip() for line in f.readlines() if line.strip()]


def _write_done(folder):
    with open(DONE_FILE, "a") as f:
        f.write(folder + "\n")


def _ffmpeg_required():
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found. Install ffmpeg to enable reel creation.")


def _escape_concat_path(path):
    # Escape single quotes for ffmpeg concat demuxer.
    return path.replace("'", "'\\''")


def _write_concat_file(paths, durations=None):
    concat_path = os.path.join(REELS_DIR, "concat_list.txt")
    with open(concat_path, "w") as f:
        for i, p in enumerate(paths):
            abs_path = os.path.abspath(p)
            safe_path = _escape_concat_path(abs_path)
            f.write(f"file '{safe_path}'\n")
            if durations and i < len(durations):
                f.write(f"duration {durations[i]}\n")
        if durations:
            abs_path = os.path.abspath(paths[-1])
            safe_path = _escape_concat_path(abs_path)
            f.write(f"file '{safe_path}'\n")
    return concat_path


def text_to_audio(folder):
    print("TTA - ", folder)
    desc_path = os.path.join(USER_UPLOADS_DIR, folder, "desc.txt")
    if not os.path.exists(desc_path):
        print("No desc.txt found, skipping TTS.")
        return None
    with open(desc_path, "r") as f:
        text = f.read()
        print(text, folder)
    # Normalize multi-line input so TTS doesn't stop at line breaks.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = ". ".join(lines) if lines else text
    text = " ".join(text.split())
    print("TTS normalized text:", text)
    if not text.strip():
        print("Description is empty, skipping TTS.")
        return None
    audio_path = text_to_speech_file(text, folder)
    return audio_path


def create_reel(folder):
    print("CR - ", folder)
    _ffmpeg_required()
    os.makedirs(REELS_DIR, exist_ok=True)

    folder_path = os.path.join(USER_UPLOADS_DIR, folder)
    if not os.path.isdir(folder_path):
        print("Folder not found, skipping reel.")
        return None

    files = sorted(os.listdir(folder_path))
    image_files = [
        os.path.join(folder_path, f) for f in files
        if os.path.splitext(f)[1].lower() in IMAGE_EXTS
    ]
    video_files = [
        os.path.join(folder_path, f) for f in files
        if os.path.splitext(f)[1].lower() in VIDEO_EXTS
    ]

    audio_path = os.path.join(folder_path, "audio.mp3")
    has_audio = os.path.exists(audio_path) and os.path.getsize(audio_path) > 0
    out_path = os.path.join(REELS_DIR, f"{folder}.mp4")

    if video_files:
        concat_file = _write_concat_file(video_files)
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_file,
        ]
        if has_audio:
            cmd += ["-i", audio_path, "-shortest"]
        cmd += [
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            out_path,
        ]
        subprocess.check_call(cmd)
        return out_path

    if image_files:
        durations = [2 for _ in image_files]
        concat_file = _write_concat_file(image_files, durations=durations)
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_file,
        ]
        if has_audio:
            cmd += ["-i", audio_path, "-shortest"]
        cmd += [
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
        ]
        if has_audio:
            cmd += ["-c:a", "aac"]
        cmd += [out_path]
        subprocess.check_call(cmd)
        return out_path

    print("No images or videos found, skipping reel.")
    return None

if __name__ == "__main__":
    while True:
        print("Processing queue...")
        done_folders = _read_done()
        try:
            folders = os.listdir(USER_UPLOADS_DIR)
        except FileNotFoundError:
            folders = []
        for folder in folders:
            if folder.startswith("."):
                continue
            if folder not in done_folders:
                text_to_audio(folder)  # Generate the audio.mp3 from desc.txt
                create_reel(folder)  # Convert the images and audio.mp3 inside the folder to a reel
                _write_done(folder)
        time.sleep(4)
