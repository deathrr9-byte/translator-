# language: Python, file: app.py
import os
import subprocess
import threading
import time
import uuid
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

JOBS = {}          # job_id -> {"status", "target", "started", "log"}
JOBS_LOCK = threading.Lock()

ALLOWED_CATEGORIES = {"mix", "whatsapp", "sms", "call", "email"}
MAX_DURATION = 600      # 10 دقائق كحد أقصى
MAX_WORKERS = 64        # سقف LaudaLe


def run_laudale(job_id, target, category, workers, duration):
    cmd = [
        "/usr/local/bin/laudale",
        "--targets", target,
        "--category", category,
        "--workers", str(workers),
        "--duration", f"{duration}s",
    ]
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "running"
            JOBS[job_id]["pid"] = proc.pid

        for line in proc.stdout:
            with JOBS_LOCK:
                if job_id in JOBS:
                    JOBS[job_id]["log"].append(line.rstrip())

        proc.wait()
        with JOBS_LOCK:
            if job_id in JOBS:
                JOBS[job_id]["status"] = "finished" if proc.returncode == 0 else "failed"
                JOBS[job_id]["returncode"] = proc.returncode
    except Exception as e:
        with JOBS_LOCK:
            if job_id in JOBS:
                JOBS[job_id]["status"] = "error"
                JOBS[job_id]["error"] = str(e)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/flood", methods=["POST"])
def api_flood():
    data = request.get_json(silent=True) or {}
    target = (data.get("target") or "").strip()
    category = (data.get("category") or "mix").strip().lower()
    workers = int(data.get("workers") or 32)
    duration = int(data.get("duration") or 120)

    # التحقق من المدخلات
    if not target or not target.startswith("+"):
        return jsonify(error="target must start with +, e.g. +967xxxxxxxxx"), 400
    if category not in ALLOWED_CATEGORIES:
        return jsonify(error=f"category must be one of {sorted(ALLOWED_CATEGORIES)}"), 400
    workers = max(1, min(workers, MAX_WORKERS))
    duration = max(10, min(duration, MAX_DURATION))

    job_id = uuid.uuid4().hex[:12]
    with JOBS_LOCK:
        JOBS[job_id] = {
            "status": "queued",
            "target": target,
            "category": category,
            "workers": workers,
            "duration": duration,
            "started": time.time(),
            "log": [],
        }

    threading.Thread(
        target=run_laudale,
        args=(job_id, target, category, workers, duration),
        daemon=True,
    ).start()

    return jsonify(job_id=job_id, status="queued")


@app.route("/api/job/<job_id>", methods=["GET"])
def api_job(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return jsonify(error="not found"), 404
    # نرجع آخر 200 سطر من اللوج فقط
    return jsonify(
        job_id=job_id,
        status=job["status"],
        target=job["target"],
        category=job["category"],
        workers=job["workers"],
        duration=job["duration"],
        elapsed=round(time.time() - job["started"], 1),
        log=job["log"][-200:],
    )


@app.route("/api/jobs", methods=["GET"])
def api_jobs():
    with JOBS_LOCK:
        summary = [
            {
                "job_id": jid,
                "status": j["status"],
                "target": j["target"],
                "elapsed": round(time.time() - j["started"], 1),
            }
            for jid, j in JOBS.items()
        ]
    return jsonify(jobs=summary)


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify(ok=True, laudale=os.path.exists("/usr/local/bin/laudale"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
