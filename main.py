from flask import Flask, render_template, request
import threading
import uuid
from werkzeug.utils import secure_filename
import os

UPLOAD_FOLDER = 'user_uploads'  # make sure this exists or will be created
ALLOWED_EXTENSIONS = {
    'pdf',
    'png',
    'jpg',
    'jpeg',
    'mp4',
    'mov',
    'm4v',
    'webm',
    'avi',
}

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


def _process_upload(rec_id):
    try:
        from generate_process import text_to_audio, create_reel
    except Exception as e:
        print("Failed to import processor:", e)
        return
    try:
        text_to_audio(rec_id)
        create_reel(rec_id)
    except Exception as e:
        print("Processing failed:", e)


def _process_upload_async(rec_id):
    thread = threading.Thread(target=_process_upload, args=(rec_id,), daemon=True)
    thread.start()

# --- Helper function ---
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/create", methods=["GET", "POST"])
def create():
    myid = str(uuid.uuid4())
    
    if request.method == "POST":
        print(request.files.keys())
        rec_id = str(request.form.get("uuid") or myid)
        desc = request.form.get("text")

        # Ensure upload directory exists
        upload_folder = app.config.get('UPLOAD_FOLDER') or UPLOAD_FOLDER
        upload_folder = str(upload_folder)
        rec_path = os.path.join(upload_folder, rec_id)
        os.makedirs(rec_path, exist_ok=True)
    

        for key, value in request.files.items():
            print(key, value)
            file = request.files[key]
            
            if file and allowed_file(file.filename or ""):
                filename = secure_filename(file.filename or "")
                if not filename:
                    continue
                file.save(os.path.join(rec_path, filename))

        # Save the description text
        with open(os.path.join(rec_path, "desc.txt"), "w") as f:
            f.write(desc or "")

        # Auto-trigger processing for this upload
        _process_upload_async(rec_id)

    return render_template("create.html", myid=myid)

@app.route("/gallery")
def gallery():
    reels_dir = os.path.join("static", "reels")
    reels = []
    try:
        mp4s = [
            f for f in os.listdir(reels_dir)
            if f.lower().endswith(".mp4")
        ]
        reels = sorted(
            mp4s,
            key=lambda f: os.path.getmtime(os.path.join(reels_dir, f)),
            reverse=True,
        )
    except FileNotFoundError:
        reels = []
    return render_template("gallery.html", reels=reels)

if __name__ == "__main__":
    app.run(debug=True)
