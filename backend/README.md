# 🧠 Backend (FastAPI)

## Before run
1. Cài dependencies
```bash
cd backend python -m venv .venv
source .venv/bin/activate # Mac/Linux 
pip install -r requirements.txt
```

2. AI 🤖 (Ollama)
```bash
brew install ollama
ollama serve
ollama pull qwen2.5:7b-instruct-q8_0
```

3. Chạy server
```bash
uvicorn app.main:app --reload
```

4. Frontend (React)
```bash
cd frontend
npm install
npm run dev
```


## 🎨 UI Diff
- 🟢 Added → nền xanh
- 🔴 Deleted → nền đỏ
- 🟡 Modified → highlight từng từ