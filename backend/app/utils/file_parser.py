import io
import pandas as pd
from pypdf import PdfReader

def parse_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes."""
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        return f"Error parsing PDF: {str(e)}"

def parse_excel(file_bytes: bytes) -> str:
    """Extract text from Excel bytes using pandas."""
    try:
        df = pd.read_excel(io.BytesIO(file_bytes))
        # Convert to a readable string format (e.g., CSV-like or table-like)
        return df.to_string(index=False)
    except Exception as e:
        return f"Error parsing Excel: {str(e)}"

def parse_text(file_bytes: bytes) -> str:
    """Extract text from generic bytes."""
    try:
        return file_bytes.decode('utf-8', errors='ignore')
    except Exception as e:
        return f"Error parsing text: {str(e)}"
