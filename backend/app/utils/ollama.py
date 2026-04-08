import subprocess
import time
import requests

OLLAMA_URL = "http://localhost:11434"

def is_ollama_running():
    try:
        requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        return True
    except:
        return False

def start_ollama():
    print("Starting Ollama...")

    try:
        subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except FileNotFoundError:
        print("Ollama is not installed")
        return False

    for _ in range(10):
        if is_ollama_running():
            print("Ollama started successfully")
            return True
        time.sleep(1)

    print("Ollama failed to start")
    return False

def ensure_model(model="qwen2.5:7b-instruct-q8_0"):
    try:
        requests.post(f"{OLLAMA_URL}/api/pull", json={"name": model})
        print(f"Model {model} ready")
    except:
        print("Cannot pull model")

def ensure_ollama():
    if is_ollama_running():
        print("Ollama is already running")
    else:
        if not start_ollama():
            return False

    ensure_model()
    return True