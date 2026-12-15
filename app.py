import hmac
import json
import os
import secrets
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "kunci-rahasia-studio-2026")

# Ubah password admin langsung di sini
ADMIN_PASSWORD = "studio123"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_DATA = os.path.join(BASE_DIR, "data.json")
DIR_UPLOAD = os.path.join(BASE_DIR, "uploads")
EKSTENSI_FOTO = {"jpg", "jpeg", "png", "webp", "gif"}

ALLOWED_ORIGINS = {
    "https://studiovelia.vercel.app",
    "https://uranous-yoshiko-scrimpily.ngrok-free.dev",
    "http://127.0.0.1:5000",
    "http://localhost:5000",
    "http://localhost:8000",
    "http://127.0.0.1:5500",
}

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


def baca_data():
    if not os.path.exists(FILE_DATA):
        simpan_data(DATA_AWAL)
        return DATA_AWAL
    with open(FILE_DATA, "r", encoding="utf-8") as f:
        return json.load(f)


def simpan_data(data):
    with open(FILE_DATA, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


@app.after_request
def cors_headers(resp):
    origin = request.headers.get("Origin", "")
    if origin in ALLOWED_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Access-Control-Allow-Credentials"] = "true"
    else:
        resp.headers["Access-Control-Allow-Origin"] = "https://studiovelia.vercel.app"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, ngrok-skip-browser-warning"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/")
def halaman_admin():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/data", methods=["GET", "OPTIONS"])
def api_data():
    if request.method == "OPTIONS":
        return ("", 204)
    return jsonify(baca_data())


@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify({"sudah_login": bool(session.get("sudah_login"))})


@app.route("/api/login", methods=["POST", "OPTIONS"])
def api_login():
    if request.method == "OPTIONS":
        return ("", 204)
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


@app.route("/api/simpan", methods=["POST", "OPTIONS"])
def api_simpan():
    if request.method == "OPTIONS":
        return ("", 204)
    if not session.get("sudah_login"):
        return jsonify({"sukses": False, "pesan": "Silakan login terlebih dahulu."}), 401
    body = request.get_json(silent=True) or {}
    if not isinstance(body.get("data"), dict):
        return jsonify({"sukses": False, "pesan": "Format data tidak valid."}), 400
    simpan_data(body["data"])
    return jsonify({"sukses": True, "pesan": "Perubahan berhasil disimpan!"})


@app.route("/api/upload", methods=["POST", "OPTIONS"])
def api_upload():
    if request.method == "OPTIONS":
        return ("", 204)
    if not session.get("sudah_login"):
        return jsonify({"sukses": False, "pesan": "Silakan login terlebih dahulu."}), 401
    file = request.files.get("gambar")
    if not file or not file.filename:
        return jsonify({"sukses": False, "pesan": "Tidak ada file yang dipilih."}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in EKSTENSI_FOTO:
        return jsonify({"sukses": False, "pesan": "Format harus JPG, PNG, WebP, atau GIF."}), 400

    os.makedirs(DIR_UPLOAD, exist_ok=True)
    nama_aman = f"karya_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(3)}.{ext}"
    file.save(os.path.join(DIR_UPLOAD, nama_aman))
    url = f"{request.host_url.rstrip('/')}/uploads/{nama_aman}"
    return jsonify({"sukses": True, "url": url, "pesan": "Foto berhasil diunggah!"})


@app.route("/uploads/<path:nama_file>")
def serve_upload(nama_file):
    return send_from_directory(DIR_UPLOAD, nama_file)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)