"""
Unit tests for Document Parser (Phase 1)
"""

import pytest
from pathlib import Path
from app.core.parser import DocumentParser, extract_text


class TestDocumentParser:
    """Test suite for document parsing functionality"""
    
    def test_pdf_support(self):
        """Test PDF format is supported"""
        assert '.pdf' in DocumentParser.SUPPORTED_FORMATS
    
    def test_docx_support(self):
        """Test DOCX format is supported"""
        assert '.docx' in DocumentParser.SUPPORTED_FORMATS
    
    def test_txt_support(self):
        """Test TXT format is supported"""
        assert '.txt' in DocumentParser.SUPPORTED_FORMATS
    
    def test_unsupported_format_raises_error(self):
        """Test that unsupported formats raise ValueError"""
        with pytest.raises(ValueError, match="Unsupported format"):
            extract_text("test.xyz", file_type=".xyz")
    
    def test_missing_file_raises_error(self):
        """Test that missing files raise FileNotFoundError"""
        with pytest.raises(FileNotFoundError):
            extract_text("nonexistent_file.pdf")


# Add integration tests when you have sample files
class TestDocumentParserIntegration:
    """Integration tests with actual files"""
    
    @pytest.mark.skipif(
        not Path("tests/data/sample_resume.pdf").exists(),
        reason="Sample PDF not available"
    )
    def test_parse_sample_pdf(self):
        """Test parsing a sample PDF resume"""
        text = extract_text("tests/data/sample_resume.pdf")
        assert len(text) > 0
        assert isinstance(text, str)
    
    @pytest.mark.skipif(
        not Path("tests/data/sample_jd.txt").exists(),
        reason="Sample TXT not available"
    )
    def test_parse_sample_txt(self):
        """Test parsing a sample job description"""
        text = extract_text("tests/data/sample_jd.txt")
        assert len(text) > 0
        assert isinstance(text, str)
