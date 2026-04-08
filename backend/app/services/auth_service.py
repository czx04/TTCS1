from fastapi import HTTPException

def login_user(data):
    if data.email == "demo@ttcs.vn" and data.password == "demo123":
        return {
            "access_token": "demo-token",
            "token_type": "bearer"
        }
    raise HTTPException(status_code=401, detail="Invalid credentials")