import os

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

def save_file(file, file_id):
    path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")

    with open(path, "wb") as f:
        f.write(file.file.read())

    return path