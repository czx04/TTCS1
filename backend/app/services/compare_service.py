from fastapi import HTTPException
from app.storage.in_memory_db import documents_db
from app.ai.pipeline import run_pipeline

def find_doc(doc_id):
    return next((d for d in documents_db if d["id"] == doc_id), None)


def compare_documents(data):
    file_a = find_doc(data.file_a_id)
    file_b = find_doc(data.file_b_id)

    if not file_a or not file_b:
        raise HTTPException(status_code=404, detail="Document not found")

    return run_pipeline(file_a["path"], file_b["path"], reindex=True)