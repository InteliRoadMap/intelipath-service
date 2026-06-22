import ipaddress
import socket
from urllib.parse import urlparse

from fastmcp import FastMCP

from app.services.markitdown_service import extract_markdown_from_url

MAX_DOCUMENT_CHARACTERS = 80_000

mcp = FastMCP("Intelipath Document Tools")


def validate_public_document_url(url: str) -> None:
    """Reject local/private destinations before the extractor makes an HTTP request."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only absolute HTTP(S) document URLs are supported.")

    if parsed.username or parsed.password:
        raise ValueError("Document URLs must not contain credentials.")

    try:
        addresses = {entry[4][0] for entry in socket.getaddrinfo(parsed.hostname, None)}
    except socket.gaierror as exception:
        raise ValueError("The document host could not be resolved.") from exception

    for address in addresses:
        if not ipaddress.ip_address(address).is_global:
            raise ValueError("Private or local network document URLs are not allowed.")


@mcp.tool(
    name="extract_document",
    description=(
        "Read a publicly accessible PDF, DOCX, XLSX, PPTX, image, or other supported document URL "
        "and return its Markdown text. Use this only when full-document detail is required or the "
        "retrieved RAG context is insufficient."
    ),
)
def extract_document(url: str) -> dict:
    """Extract a bounded Markdown representation of a public document URL."""
    validate_public_document_url(url)
    markdown = extract_markdown_from_url(url)
    truncated = len(markdown) > MAX_DOCUMENT_CHARACTERS
    returned_markdown = markdown[:MAX_DOCUMENT_CHARACTERS]

    return {
        "markdown": returned_markdown,
        "character_count": len(markdown),
        "truncated": truncated,
        "next_action": (
            "The document exceeds the safe tool output limit; use the available text and state that "
            "the complete document could not fit in context."
            if truncated
            else ""
        ),
    }
