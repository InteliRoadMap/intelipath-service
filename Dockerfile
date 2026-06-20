FROM python:3.10-slim

# Install system dependencies (curl is needed by the CurlEngine)
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Set working directory
# Use the official Python slim image for a smaller footprint
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Copy requirements and install them
# Copy the requirements file into the container
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . /app
COPY . .

# Add the /app directory to PYTHONPATH so imports like 'from app.api...' work
ENV PYTHONPATH=/app

# Expose the FastAPI port
# Expose the port the app runs on
EXPOSE 8000

# Run the application
# Command to run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
