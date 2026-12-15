import ngrok

def connect_ngrok():
    forwarder = ngrok.forward("http://127.0.0.1:5000", authtoken_from_env=True, domain="uranous-yoshiko-scrimpily.ngrok-free.dev")
    print(f"Available at: {forwarder.url()}")

connect_ngrok()
input("Ngrok aktif! Biarkan terminal ini terbuka (tekan Enter untuk berhenti)...\n")