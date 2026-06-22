# Intelipath AI Service

FastAPI service for Intelipath backend tasks:

- Document extraction from remote files using MarkItDown
- Skill extraction from job descriptions
- TopCV recruitment scraping through an OS-level curl engine

## Requirements

- Python 3.11
- curl available on PATH for local scraper runs

Docker installs curl automatically.

## Configuration

The app reads environment variables from `.env` in the project root when present.

```env
THREAD_SLEEP=500
TOPCV_TARGET=https://www.topcv.vn/tim-viec-lam-cong-nghe-thong-tin-cr257
LINKEDIN_TARGET=https://vn.linkedin.com/jobs
```

Defaults are defined in `app/config/config.py`.

## Run Locally

Create and activate the virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Start the API:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

On Windows, you can also run:

```powershell
.\app\run.bat
```

## Run in Docker

Build the image:

```bash
docker build -t intelipath-ai-service .
```

Run the container:

```bash
docker run -d -p 8000:8000 --name intelipath-ai-service intelipath-ai-service
```

## API

Once the server is running:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

Main endpoints:

- `POST /api/extract`
- `POST /api/extract-skills`
- `GET /api/v1/scraper/scrape/topcv/{limit}`
- MCP Streamable HTTP: `http://localhost:8000/mcp`
