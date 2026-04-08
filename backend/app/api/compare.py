from fastapi import APIRouter
from app.models.compare import CompareRequest
from app.services.compare_service import compare_documents

router = APIRouter()

@router.post("")
def compare(data: CompareRequest):
    return compare_documents(data)