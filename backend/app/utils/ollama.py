import subprocess
import time
import os
import requests

from app.ai.config import OLLAMA_MODEL, OLLAMA_OFFLINE, OLLAMA_URL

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
    model = os.getenv("OLLAMA_MODEL", model)
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        response.raise_for_status()
        models = response.json().get("models", [])
        local_names = {item.get("name") for item in models} | {item.get("model") for item in models}
        if model in local_names:
            print(f"Model {model} ready")
            return True

        if OLLAMA_OFFLINE:
            print(f"Model {model} not found locally. Disable OLLAMA_OFFLINE or run: ollama pull {model}")
            return False

        requests.post(f"{OLLAMA_URL}/api/pull", json={"name": model, "stream": False}, timeout=600)
        print(f"Model {model} ready")
        return True
    except Exception as exc:
        print(f"Cannot prepare model {model}: {exc}")
        return False

def ensure_ollama():
    if is_ollama_running():
        print("Ollama is already running")
    else:
        if not start_ollama():
            return False

    return ensure_model(OLLAMA_MODEL)
