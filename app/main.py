from fastapi import FastAPI
from app.api.endpoints import extraction

app = FastAPI(
    title="Intelipath AI Service",
    description="Handling AI tasks like document extraction using MarkItDown.",
    version="1.0.0"
)

# Include Routers
app.include_router(extraction.router, prefix="/api", tags=["Extraction"])

@app.get("/")
async def root():
    return {"message": "Welcome to Intelipath AI Service API. Use /docs to view Swagger UI."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
