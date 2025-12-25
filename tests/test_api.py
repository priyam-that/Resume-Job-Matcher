"""
API Integration Tests (Phase 1)
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestHealthEndpoints:
    """Test health check endpoints"""
    
    def test_root_endpoint(self):
        """Test root endpoint returns status"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "online"
        assert "version" in data
    
    def test_health_endpoint(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "components" in data


class TestParseAPI:
    """Test document parsing API endpoints"""
    
    def test_parse_endpoint_without_file(self):
        """Test parse endpoint requires a file"""
        response = client.post("/api/v1/parse")
        assert response.status_code == 422  # Unprocessable Entity
    
    # Add more tests when you have sample files
    @pytest.mark.skip(reason="Requires sample files")
    def test_parse_pdf_file(self):
        """Test parsing a PDF file"""
        with open("tests/data/sample_resume.pdf", "rb") as f:
            response = client.post(
                "/api/v1/parse",
                files={"file": ("resume.pdf", f, "application/pdf")}
            )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "text" in data
        assert len(data["text"]) > 0
