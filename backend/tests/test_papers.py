import io
import pytest

def test_upload_non_pdf_file_rejected(client, auth_headers):
    """Tests that non-PDF files are rejected."""
    fake_txt_file = io.BytesIO(b"Hello world, not a pdf")
    files = [("files", ("test.txt", fake_txt_file, "text/plain"))]
    response = client.post("/api/v1/papers/upload", files=files, headers=auth_headers)
    assert response.status_code == 400
    assert "not a valid pdf" in response.json()["detail"].lower()

def test_upload_fake_pdf_magic_bytes_rejected(client, auth_headers):
    """Tests that files with .pdf extension but invalid magic bytes are rejected."""
    fake_pdf = io.BytesIO(b"Not really a PDF document even though named pdf")
    files = [("files", ("paper.pdf", fake_pdf, "application/pdf"))]
    response = client.post("/api/v1/papers/upload", files=files, headers=auth_headers)
    assert response.status_code == 400
    assert "binary signature validation" in response.json()["detail"].lower()

def test_upload_valid_pdf_magic_bytes(client, auth_headers):
    """Tests that files with valid PDF magic bytes (%PDF-1.4) are accepted."""
    valid_pdf = io.BytesIO(b"%PDF-1.4\n1 0 obj\n<<\n/Title (Attention Is All You Need)\n>>\nendobj\ntrailer\n<<>>\n%%EOF")
    files = [("files", ("valid_paper.pdf", valid_pdf, "application/pdf"))]
    response = client.post("/api/v1/papers/upload", files=files, headers=auth_headers)
    assert response.status_code == 201
    papers = response.json()
    assert len(papers) == 1
    assert "id" in papers[0]
    assert papers[0]["filename"] == "valid_paper.pdf"

def test_list_papers_returns_uploaded(client, auth_headers):
    """Tests paper listing for authenticated user."""
    # Upload one paper first
    valid_pdf = io.BytesIO(b"%PDF-1.4\nSample PDF text\n%%EOF")
    files = [("files", ("sample.pdf", valid_pdf, "application/pdf"))]
    upload_res = client.post("/api/v1/papers/upload", files=files, headers=auth_headers)
    assert upload_res.status_code == 201

    # List papers
    list_res = client.get("/api/v1/papers", headers=auth_headers)
    assert list_res.status_code == 200
    data = list_res.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1
