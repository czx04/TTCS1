from fastapi import APIRouter
from app.models.auth import LoginRequest
from app.services.auth_service import login_user

router = APIRouter()

@router.post("/login")
def login(data: LoginRequest):
    return login_user(data)