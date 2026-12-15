import hmac
import json
import os
import secrets
import urllib.error
import urllib.request
from datetime import datetime
from flask import Flask, jsonify, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "kunci-rahasia-studio-2026")

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "studio123")
EKSTENSI_FOTO = {"jpg", "jpeg", "png", "webp", "gif"}


def ambil_env(*nama_atau_akhiran):
    for key, val in os.environ.items():
        if val and any(key == suf or key.endswith("_" + suf) for suf in nama_atau_akhiran):
            return val.strip()
    return ""


REDIS_URL = ambil_env("KV_REST_API_URL", "UPSTASH_REDIS_REST_URL").rstrip("/")
REDIS_TOKEN = ambil_env("KV_REST_API_TOKEN", "UPSTASH_REDIS_REST_TOKEN")
BLOB_TOKEN = ambil_env("BLOB_READ_WRITE_TOKEN")

DATA_AWAL = {
    "warna": {"primer": "#2c4a3e", "sekunder": "#71717a", "latar": "#f7f6f2", "teks": "#18181b"},
    "umum": {"nama_studio": "Karsa Visual Studio", "footer_teks": "© 2026 Karsa Visual Studio — UI Web & Desain Gambar."},
    "hero": {
        "badge": "Studio UI Web & Desain Gambar",
        "judul": "Antarmuka web dan visual merek yang dirancang dengan tenang dan presisi.",
        "subjudul": "Kami membantu bisnis dan kreator menyusun tampilan website yang mudah dipahami pengunjung serta ilustrasi merek yang konsisten.",
        "tombol": "Diskusi Proyek",
    },
    "bagian_jasa": {"judul": "Layanan", "subjudul": "Setiap proyek dikerjakan bertahap mulai dari riset struktur hingga aset desain siap pakai."},
    "jasa": [
        {"nama": "Desain UI Landing Page", "harga": "Rp 2.500.000", "deskripsi": "Perancangan satu halaman website terstruktur untuk desktop dan ponsel."},
        {"nama": "Desain UI Web Aplikasi", "harga": "Mulai Rp 5.500.000", "deskripsi": "Perancangan hingga enam halaman antarmuka web beserta sistem desain."},
        {"nama": "Desain Gambar & Ilustrasi Brand", "harga": "Rp 1.200.000", "deskripsi": "Pembuatan ilustrasi editorial dan aset visual website yang selaras."},
    ],
    "bagian_galeri": {"judul": "Karya Pilihan", "subjudul": "Dokumentasi proyek UI web dan desain gambar bersama klien."},
    "galeri": [],
    "kontak": {
        "judul": "Mulai Diskusi",
        "subjudul": "Ceritakan kebutuhan website atau desain gambar Anda.",
        "email": "halo@karsavisual.id",
        "whatsapp": "6281234567890",
        "alamat": "Semarang, Jawa Tengah",
        "tombol": "Kirim Pesan WhatsApp",
    },
}


def redis_command(args):
    req = urllib.request.Request(
        REDIS_URL,
        data=json.dumps(args).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {REDIS_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as res:
        return json.loads(res.read().decode("utf-8"))


def baca_data():
    if not REDIS_URL or not REDIS_TOKEN:
        return DATA_AWAL
    try:
        hasil = redis_command(["GET", "studio_data"]).get("result")
        if not hasil:
            simpan_data(DATA_AWAL)
            return DATA_AWAL
        return json.loads(hasil)
    except Exception:
        return DATA_AWAL


def simpan_data(data):
    if not REDIS_URL or not REDIS_TOKEN:
        raise RuntimeError("Upstash Redis belum dihubungkan di tab Storage Vercel.")
    redis_command(["SET", "studio_data", json.dumps(data, ensure_ascii=False)])


@app.before_request
def tangani_options():
    if request.method == "OPTIONS":
        return ("", 204)


@app.after_request
def cors_headers(resp):
    resp.headers["Access-Control-Allow-Origin"] = "https://studiovelia.vercel.app"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, ngrok-skip-browser-warning"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/api/data", methods=["GET"])
def api_data():
    return jsonify(baca_data())


@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify({"sudah_login": bool(session.get("sudah_login"))})


@app.route("/api/login", methods=["POST"])
def api_login():
    body = request.get_json(silent=True) or {}
    pw = str(body.get("password", ""))
    if hmac.compare_digest(pw, ADMIN_PASSWORD):
        session["sudah_login"] = True
        return jsonify({"sukses": True, "pesan": "Berhasil masuk."})
    return jsonify({"sukses": False, "pesan": "Password salah."}), 401


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"sukses": True})


@app.route("/api/simpan", methods=["POST"])
def api_simpan():
    if not session.get("sudah_login"):
        return jsonify({"sukses": False, "pesan": "Silakan login terlebih dahulu."}), 401
    body = request.get_json(silent=True) or {}
    if not isinstance(body.get("data"), dict):
        return jsonify({"sukses": False, "pesan": "Format data tidak valid."}), 400
    try:
        simpan_data(body["data"])
        return jsonify({"sukses": True, "pesan": "Perubahan berhasil disimpan!"})
    except Exception as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 500


@app.route("/api/upload", methods=["POST"])
def api_upload():
    if not session.get("sudah_login"):
        return jsonify({"sukses": False, "pesan": "Silakan login terlebih dahulu."}), 401
    if not BLOB_TOKEN:
        return jsonify({"sukses": False, "pesan": "Vercel Blob belum dihubungkan di tab Storage Vercel."}), 500

    file = request.files.get("gambar")
    if not file or not file.filename:
        return jsonify({"sukses": False, "pesan": "Tidak ada file yang dipilih."}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in EKSTENSI_FOTO:
        return jsonify({"sukses": False, "pesan": "Format harus JPG, PNG, WebP, atau GIF."}), 400

    nama_aman = f"karya_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(3)}.{ext}"
    mime = file.mimetype or "application/octet-stream"
    req = urllib.request.Request(
        f"https://blob.vercel-storage.com/{nama_aman}",
        data=file.read(),
        headers={
            "Authorization": f"Bearer {BLOB_TOKEN}",
            "Content-Type": mime,
            "x-api-version": "7",
        },
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            hasil = json.loads(res.read().decode("utf-8"))
        return jsonify({"sukses": True, "url": hasil["url"], "pesan": "Foto berhasil diunggah!"})
    except urllib.error.HTTPError as e:
        return jsonify({"sukses": False, "pesan": f"Gagal upload ke Blob ({e.code})."}), 500
