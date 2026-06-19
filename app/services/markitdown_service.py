from markitdown import MarkItDown
import requests
import tempfile
import os
import urllib.parse
import logging

logger = logging.getLogger(__name__)

# Initialize once to reuse the instance
md = MarkItDown()

def extract_markdown_from_url(url: str) -> str:
    logger.info(f"Downloading file from URL: {url}")
    
    # Download the file from the URL with a User-Agent to avoid 403
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    # Get filename and extension from URL
    parsed_url = urllib.parse.urlparse(url)
    filename = os.path.basename(parsed_url.path)
    if not filename or '.' not in filename:
        filename = "temp.file"
        
    # Create a temporary file to save the downloaded content
    with tempfile.NamedTemporaryFile(delete=False, suffix="_" + filename) as temp_file:
        temp_file.write(response.content)
        temp_file_path = temp_file.name

    try:
        logger.info(f"File downloaded successfully: {filename}. Starting MarkItDown conversion...")
        # Convert using MarkItDown
        result = md.convert(temp_file_path)
        logger.info(f"Extraction successful: {len(result.text_content)} characters extracted.")
        return result.text_content
    finally:
        # Clean up the temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
