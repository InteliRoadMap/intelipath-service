# Intelipath AI Service

This handles heavy AI computations and data extractions (like converting PDFs to Markdown) for the Intelipath application.

## Architecture
- **Framework**: FastAPI
- **Core Library**: MarkItDown (by Microsoft)
- **Role**: AI Worker Node (Stateless)

## 🛠️ Setup Instructions

### 1. Create a Virtual Environment
```bash
python -m venv venv
```

### 2. Activate the Virtual Environment
- **Windows**:
  ```bash
  venv\Scripts\activate
  ```
- **Mac/Linux**:
  ```bash
  source venv/bin/activate
  ```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## API Documentation
Once the server is running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Redoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
