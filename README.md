# Intelipath AI Service

This handles heavy AI computations and data extractions (like converting PDFs to Markdown) for the Intelipath application.

## Architecture
- **Framework**: FastAPI
- **Core Library**: MarkItDown (by Microsoft)
- **Role**: AI Worker Node (Stateless)

## 🛠️ Setup Instructions

### 1. Create a Virtual Environment
# Intelipath Jobscraper Service

A fast, lightweight, and stateless web scraping API built with **FastAPI** and **Python**. It is designed to scrape job recruitment listings from platforms like TopCV and parse them into a structured JSON format.

## Key Features
- **Stateless Architecture:** Operates entirely in-memory without needing a database connection. Data is parsed and immediately returned as a JSON response.
- **CloudFlare Bypass:** Uses an OS-level `curl` subprocess engine to effectively bypass CloudFlare anti-bot protections and strict rate limiting.
- **Dynamic Translation & Standardization:** Automatically translates Vietnamese property keys into standard English `snake_case` keys for easy backend consumption.

## Configuration
The application falls back to defaults defined in `app/config/config.py`. However, you can configure the behavior by creating a `.env` file in the root directory:

```env
THREAD_SLEEP=500  # Delay between requests in milliseconds
TOPCV_TARGET=https://www.topcv.vn/viec-lam
```

## How to Run Locally

### Option 1: Quick Start (Windows)
Double-click the `run.bat` file in the project directory, or run it via terminal:
```bash
python -m venv venv
.\run.bat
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
### Option 2: Manual Start
Activate your virtual environment and start the Uvicorn server:
```bash
venv\Scripts\activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## How to Run in Docker
The project includes a `Dockerfile` for easy cross-platform deployment. The internal `CurlEngine` automatically detects Linux and runs the appropriate OS-level `curl` command.

1. **Build the image:**
```bash
docker build -t jobscraper-api .
```

### 3. Install Dependencies
2. **Run the container:**
```bash
pip install -r requirements.txt
docker run -d -p 8000:8000 --name jobscraper-container jobscraper-api
```

### 4. Run the Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## API Documentation
Once the server is running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Redoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Usage
Once the server is running, navigate to the interactive Swagger UI documentation to trigger the scraper:
`http://localhost:8000/docs`