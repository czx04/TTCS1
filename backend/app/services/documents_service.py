import uuid
import os
from fastapi import UploadFile
from app.storage.file_storage import save_file
from app.storage.in_memory_db import documents_db

async def upload_files(files: list[UploadFile]):
    results = []

    for file in files:
        file_id = str(uuid.uuid4())
        path = save_file(file, file_id)

        size_kb = os.path.getsize(path) / 1024

        doc = {
            "id": file_id,
            "name": file.filename,
            "path": path,
            "size": f"{round(size_kb,1)} KB",
            "status": "ready"
        }

        documents_db.append(doc)
        results.append(doc)

    return results


def get_all_documents():
    return documents_db