from fastapi import APIRouter, UploadFile, File
from app.services.documents_service import upload_files, get_all_documents

router = APIRouter()

@router.post("/upload")
async def upload(files: list[UploadFile] = File(...)):
    return await upload_files(files)

@router.get("")
def get_documents():
    return get_all_documents()