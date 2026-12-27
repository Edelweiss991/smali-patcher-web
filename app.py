import os
import uuid
from flask import Flask, render_template, request, send_file, Response, jsonify, abort
from patcher import patch_services_jar, PATTERNS

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

JOBS = {}


@app.errorhandler(413)
def upload_too_large(_error):
    return jsonify({"error": "File terlalu besar (maksimal 64 MB)."}), 413


@app.route("/")
def home():
    return render_template("index.html", patterns=PATTERNS)


@app.route("/patch", methods=["POST"])
def patch():
    uploaded_file = request.files.get("jar")
    if not uploaded_file or not uploaded_file.filename or not uploaded_file.filename.lower().endswith(".jar"):
        return jsonify({"error": "Pilih file services.jar (.jar)"}), 400

    selected = set(request.form.getlist("patterns"))
    invalid = selected - set(PATTERNS.keys())
    if invalid:
        return jsonify({"error": f"Pola tidak dikenal: {', '.join(sorted(invalid))}"}), 400
    if not selected:
        return jsonify({"error": "Pilih minimal 1 pola patch"}), 400

    uid = uuid.uuid4().hex
    source_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{uid}_services.jar")
    uploaded_file.save(source_path)

    try:
        output_jar, logs, summary = patch_services_jar(source_path, selected)
        JOBS[uid] = {"jar": output_jar, "log": summary}
        return jsonify({
            "summary": summary,
            "logs": logs,
            "jar_url": f"/download/{uid}",
            "log_url": f"/log/{uid}",
        })
    except Exception:
        app.logger.exception("JAR patching failed")
        return jsonify({"error": "Proses patch gagal. Periksa file dan konfigurasi, lalu coba lagi."}), 500


@app.route("/download/<uid>")
def download(uid):
    job = JOBS.get(uid)
    if not job or not os.path.exists(job["jar"]):
        abort(404)
    return send_file(job["jar"], as_attachment=True,
                     download_name="services_patched.jar")


@app.route("/log/<uid>")
def log(uid):
    job = JOBS.get(uid)
    if not job:
        abort(404)
    return Response(job["log"], mimetype="text/plain",
                    headers={"Content-Disposition":
                             f"attachment; filename=patch_log_{uid}.txt"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
