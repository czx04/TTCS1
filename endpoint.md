# API Endpoints - Legal Document Comparison RAG

## Tech Stack

| Component        | Technology                                     |
| ---------------- | ---------------------------------------------- |
| **Frontend**     | React + Vite                                   |
| **Backend**      | FastAPI (Python)                               |
| **Database**     | PostgreSQL (users, docs, comparisons)          |
| **Vector Store** | ChromaDB (local)                               |
| **Embedding**    | HuggingFace `vietnamese-bi-encoder`            |
| **LLM**          | Ollama - Qwen2.5 7B `qwen2.5:7b-instruct-q8_0` |

## UI Panels

- **📤 Upload**: Drag & drop document, show progress
- **📋 Documents**: List docs, delete option
- **🔍 Compare**: Select 2 docs, show progress
- **📊 Results**: Show comparison + citations

---

## Endpoints

### 1.1 Health Check

```
GET /api/health
```

Response:

```json
{
  "status": "ok",
  "services": {
    "api": "ok",
    "database": "ok",
    "ollama": "ok"
  }
}
```

---

## 2. Authentication Endpoints

### 2.1 Login

```
POST /api/auth/login
```

Request:

```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

Response:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### 2.2 Logout

```
POST /api/auth/logout
```

Headers:

```
Authorization: Bearer <access_token>
```

Response:

```json
{
  "message": "Logged out successfully"
}
```

---

## 3. Document Management Endpoints

### 3.1 Upload Document

```
POST /api/documents/upload
```

Headers:

```
Authorization: Bearer <access_token>
Content-Type: multipart/form-data
```

Form Data:

```
- file: binary (DOCX, PDF, or TXT)
- description: string (optional)
```

Response:

```json
{
  "id": "doc-uuid-001",
  "filename": "contract_v1.docx",
  "file_size": 1024576,
  "uploaded_at": "2026-04-05T10:30:00Z",
  "status": "processing",
  "embedding_progress": "0%"
}
```

Status Codes: `202 Accepted`, `400 Bad Request`, `401 Unauthorized`, `413 Payload Too Large`

### 3.2 List Documents

```
GET /api/documents
```

Headers:

```
Authorization: Bearer <access_token>
```

Response:

```json
{
  "items": [
    {
      "id": "doc-uuid-001",
      "filename": "contract_v1.docx",
      "file_size": 1024576,
      "uploaded_at": "2026-04-05T10:30:00Z",
      "status": "completed",
      "total_articles": 257,
      "embedding_progress": "100%"
    }
  ]
}
```

### 3.3 Delete Document

```
DELETE /api/documents/{document_id}
```

Headers:

```
Authorization: Bearer <access_token>
```

Response:

```json
{
  "id": "doc-uuid-001",
  "message": "Document deleted successfully"
}
```

---

## 4. Document Comparison Endpoints

### 4.1 Request Comparison

```
POST /api/comparisons
```

Headers:

```
Authorization: Bearer <access_token>
Content-Type: application/json
```

Request:

```json
{
  "document_a_id": "doc-uuid-001",
  "document_b_id": "doc-uuid-002"
}
```

Response:

```json
{
  "comparison_id": "cmp-uuid-001",
  "status": "queued",
  "job_id": "job-uuid-abc123"
}
```

Status Codes: `202 Accepted`, `400 Bad Request`, `401 Unauthorized`

### 4.2 Get Comparison Results

```
GET /api/comparisons/{comparison_id}
```

Headers:

```
Authorization: Bearer <access_token>
```

Response:

```json
{
  "comparison_id": "cmp-uuid-001",
  "status": "completed",
  "file_a": "contract_v1.docx",
  "file_b": "contract_v2.docx",
  "total": 257,
  "compared": 2,
  "skipped_identical": 255,
  "results": [
    {
      "article": "7",
      "change_type": "modified",
      "analysis": "Chủ tịch Ủy ban nhân dân cấp tỉnh trong Điều 7 của Chunk A chịu trách nhiệm...",
      "citation_a": {
        "file": "contract_v1.docx",
        "article": "7"
      },
      "citation_b": {
        "file": "contract_v2.docx",
        "article": "7"
      },
      "evidence_a": "Điều 7. Người chịu trách nhiệm trước Nhà nước...",
      "evidence_b": "Điều 7. Người chịu trách nhiệm trước Nhà nước..."
    }
  ],
  "metrics": {
    "change_type_counts": {
      "added": 0,
      "deleted": 0,
      "modified": 2
    }
  }
}
```

Status Codes: `200 OK`, `202 Processing`, `404 Not Found`

---

## 5. WebSocket - Real-time Progress

### Comparison Progress

```
WS /api/ws/comparisons/{comparison_id}
```

**Headers**: `Authorization: Bearer <access_token>`

**Message from server**:

```json
{
  "type": "progress",
  "comparison_id": "cmp-uuid-001",
  "status": "processing",
  "progress": {
    "overall_percent": 52,
    "current_step": "llm_analysis",
    "message": "Running LLM analysis... (1/257 articles)"
  },
  "timestamp": "2026-04-05T12:02:30Z"
}
```

### Document Upload Progress

```
WS /api/ws/documents/{document_id}
```

**Message from server**:

```json
{
  "type": "progress",
  "document_id": "doc-uuid-001",
  "status": "processing",
  "progress": {
    "overall_percent": 75,
    "current_step": "embedding",
    "message": "Embedding chunks... (450/582)"
  },
  "timestamp": "2026-04-05T10:35:30Z"
}
```

---

## Error Response

```json
{
  "error": {
    "code": "AUTH_FAILED",
    "message": "Authentication failed"
  }
}
```

**Common Codes**: `AUTH_FAILED`, `INVALID_INPUT`, `NOT_FOUND`, `CONFLICT`, `INTERNAL_ERROR`

---

## Database Schema

### Users

```sql
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email VARCHAR UNIQUE NOT NULL,
  password_hash VARCHAR NOT NULL,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```

### Documents

```sql
CREATE TABLE documents (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  filename VARCHAR NOT NULL,
  file_size BIGINT,
  status VARCHAR DEFAULT 'processing',
  total_articles INT,
  uploaded_at TIMESTAMP DEFAULT NOW(),
  completed_at TIMESTAMP
);
```

### Comparisons

```sql
CREATE TABLE comparisons (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  document_a_id UUID REFERENCES documents(id),
  document_b_id UUID REFERENCES documents(id),
  status VARCHAR DEFAULT 'queued',
  result JSONB,
  created_at TIMESTAMP DEFAULT NOW(),
  completed_at TIMESTAMP
);
```

---

## Notes

- **Base URL**: `http://localhost:8000/api` (dev)
- **Auth**: JWT token, 1 hour expiry
- **Processing**: Async jobs with WebSocket progress updates
- **Cache**: 30-day TTL for comparison results
