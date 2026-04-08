from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, documents, compare
from app.utils.ollama import ensure_ollama

app = FastAPI(title="DocDiff API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    print("Checking Ollama...")
    ensure_ollama()

app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(documents.router, prefix="/documents", tags=["Documents"])
app.include_router(compare.router, prefix="/compare", tags=["Compare"])

@app.get("/")
def root():
    return {"message": "Backend chạy rồiii..."}