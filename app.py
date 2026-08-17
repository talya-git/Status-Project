from flask import Flask, render_template, request, jsonify, send_file
import os, threading
from builder import build_video

app = Flask(__name__)
ASSETS_DIR = "assets"
OUTPUT_PATH = "output/status.mp4"
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs("output", exist_ok=True)

build_status = {"state": "idle", "message": ""}  # idle | building | done | error

EXPECTED_FILES = [
    {"key": "01_drone",     "label": "סרטון רחפן",     "accept": "video/*"},
    {"key": "02_exterior",  "label": "חזית הנכס",       "accept": "image/*"},
    {"key": "03_living",    "label": "סלון",             "accept": "image/*"},
    {"key": "04_floorplan", "label": "תוכנית דירה",     "accept": "image/*"},
    {"key": "05_render",    "label": "הדמיה",            "accept": "image/*"},
    {"key": "06_kitchen",   "label": "מטבח",             "accept": "image/*"},
    {"key": "07_bedroom",   "label": "חדר שינה",         "accept": "image/*"},
    {"key": "logo",         "label": "לוגו (אופציונלי)", "accept": "image/*"},
]

@app.route("/")
def index():
    uploaded = {f for f in os.listdir(ASSETS_DIR)}
    files_status = []
    for f in EXPECTED_FILES:
        match = next((u for u in uploaded if u.startswith(f["key"])), None)
        files_status.append({**f, "uploaded": bool(match), "filename": match or ""})
    return render_template("index.html", files=files_status)

@app.route("/upload", methods=["POST"])
def upload():
    key = request.form.get("key")
    file = request.files.get("file")
    if not file or not key:
        return jsonify({"ok": False, "error": "חסר קובץ או מפתח"})
    ext = os.path.splitext(file.filename)[1]
    filename = f"{key}{ext}"
    file.save(os.path.join(ASSETS_DIR, filename))
    return jsonify({"ok": True, "filename": filename})

@app.route("/build", methods=["POST"])
def build():
    if build_status["state"] == "building":
        return jsonify({"ok": False, "error": "כבר בתהליך בנייה"})
    def run():
        build_status["state"] = "building"
        build_status["message"] = "יוצר סרטון..."
        try:
            build_video()
            build_status["state"] = "done"
            build_status["message"] = "הסרטון מוכן!"
        except Exception as e:
            build_status["state"] = "error"
            build_status["message"] = str(e)
    threading.Thread(target=run, daemon=True).start()
    return jsonify({"ok": True})

@app.route("/status")
def status():
    return jsonify(build_status)

@app.route("/download")
def download():
    if not os.path.exists(OUTPUT_PATH):
        return "הסרטון לא נמצא", 404
    return send_file(OUTPUT_PATH, as_attachment=True, download_name="status.mp4")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
