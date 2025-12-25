"""
Resume & Job Description Parser
--------------------------------
Phase 1: Document Ingestion Engine

Supports:
- PDF (via pdfplumber)
- DOCX (via python-docx)
- TXT (plain text)

Production-grade error handling and logging included.
"""

import logging
from pathlib import Path
from typing import Union, Optional
import io

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    from docx import Document
except ImportError:
    Document = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentParser:
    """
    Production-grade document parser for resumes and job descriptions.
    Handles multiple file formats with robust error handling.
    """
    
    SUPPORTED_FORMATS = {'.pdf', '.docx', '.txt'}
    
    @staticmethod
    def extract_text(file_path: Union[str, Path, io.BytesIO], 
                     file_type: Optional[str] = None) -> str:
        """
        Extract text from resume or job description file.
        
        Args:
            file_path: Path to file or BytesIO object
            file_type: File extension (e.g., '.pdf', '.docx'). 
                      Auto-detected if file_path is a Path/str
        
        Returns:
            Extracted text as string
            
        Raises:
            ValueError: If file format is unsupported
            Exception: If extraction fails
        """
        
        # Determine and validate file type
        if isinstance(file_path, (str, Path)):
            file_path = Path(file_path)
            # If caller provided file_type explicitly, validate it first
            if file_type is not None:
                file_type = file_type.lower()
                if file_type not in DocumentParser.SUPPORTED_FORMATS:
                    raise ValueError(f"Unsupported format: {file_type}. Supported: {DocumentParser.SUPPORTED_FORMATS}")
            # Then check file existence and auto-detect type when not provided
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            if file_type is None:
                file_type = file_path.suffix.lower()
        else:
            # BytesIO requires explicit file_type
            if not file_type:
                raise ValueError("file_type must be provided for BytesIO objects")
            file_type = file_type.lower()
            if file_type not in DocumentParser.SUPPORTED_FORMATS:
                raise ValueError(f"Unsupported format: {file_type}. Supported: {DocumentParser.SUPPORTED_FORMATS}")
        
        # Route to appropriate parser
        try:
            if file_type == '.pdf':
                return DocumentParser._extract_from_pdf(file_path)
            elif file_type == '.docx':
                return DocumentParser._extract_from_docx(file_path)
            elif file_type == '.txt':
                return DocumentParser._extract_from_txt(file_path)
        except Exception as e:
            logger.error(f"Failed to extract text from {file_type}: {str(e)}")
            raise
    
    @staticmethod
    def _extract_from_pdf(file_path: Union[Path, io.BytesIO]) -> str:
        """Extract text from PDF using pdfplumber."""
        if pdfplumber is None:
            raise ImportError(
                "pdfplumber is required for PDF parsing. "
                "Install it with: pip install pdfplumber"
            )
        
        text_content = []
        
        try:
            with pdfplumber.open(file_path) as pdf:
                logger.info(f"Processing PDF with {len(pdf.pages)} pages")
                
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    
                    if page_text:
                        text_content.append(page_text)
                        logger.debug(f"Extracted {len(page_text)} chars from page {page_num}")
                    else:
                        logger.warning(f"No text found on page {page_num}")
        
        except Exception as e:
            logger.error(f"PDF extraction error: {str(e)}")
            raise
        
        if not text_content:
            logger.warning("No text extracted from PDF")
            return ""
        
        full_text = "\n\n".join(text_content)
        logger.info(f"Successfully extracted {len(full_text)} characters from PDF")
        
        return full_text
    
    @staticmethod
    def _extract_from_docx(file_path: Union[Path, io.BytesIO]) -> str:
        """Extract text from DOCX using python-docx."""
        if Document is None:
            raise ImportError(
                "python-docx is required for DOCX parsing. "
                "Install it with: pip install python-docx"
            )
        
        try:
            doc = Document(file_path)
            
            # Extract text from paragraphs
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            
            # Extract text from tables
            table_text = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        table_text.append(" | ".join(row_text))
            
            # Combine all text
            all_text = paragraphs + table_text
            full_text = "\n\n".join(all_text)
            
            logger.info(
                f"Successfully extracted {len(full_text)} characters from DOCX "
                f"({len(paragraphs)} paragraphs, {len(table_text)} table rows)"
            )
            
            return full_text
        
        except Exception as e:
            logger.error(f"DOCX extraction error: {str(e)}")
            raise
    
    @staticmethod
    def _extract_from_txt(file_path: Union[Path, io.BytesIO]) -> str:
        """Extract text from plain text file."""
        try:
            if isinstance(file_path, io.BytesIO):
                text = file_path.read().decode('utf-8')
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
            
            logger.info(f"Successfully extracted {len(text)} characters from TXT")
            return text
        
        except UnicodeDecodeError:
            # Try alternate encoding
            logger.warning("UTF-8 decoding failed, trying latin-1")
            if isinstance(file_path, io.BytesIO):
                file_path.seek(0)
                text = file_path.read().decode('latin-1')
            else:
                with open(file_path, 'r', encoding='latin-1') as f:
                    text = f.read()
            
            return text
        
        except Exception as e:
            logger.error(f"TXT extraction error: {str(e)}")
            raise


# Convenience function for simple use cases
def extract_text(file_path: Union[str, Path, io.BytesIO], 
                file_type: Optional[str] = None) -> str:
    """
    Quick function to extract text from a document.
    
    Usage:
        text = extract_text("resume.pdf")
        text = extract_text(uploaded_file, file_type=".docx")
    """
    return DocumentParser.extract_text(file_path, file_type)


if __name__ == "__main__":
    # Test the parser
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python parser.py <file_path>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    
    try:
        text = extract_text(file_path)
        print("\n" + "="*50)
        print("EXTRACTED TEXT")
        print("="*50 + "\n")
        print(text)
        print("\n" + "="*50)
        print(f"Total characters: {len(text)}")
        print("="*50)
    
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
