import io
import pytest

def test_chat_session_create_and_send_message(client, auth_headers):
    """Tests full chat flow: create session, send message with depth parameter, retrieve messages."""
    # 1. Upload a paper
    valid_pdf = io.BytesIO(b"%PDF-1.4\n1 0 obj\nAbstract: Deep learning for science.\n%%EOF")
    files = [("files", ("ml_science.pdf", valid_pdf, "application/pdf"))]
    upload_res = client.post("/api/v1/papers/upload", files=files, headers=auth_headers)
    paper_id = upload_res.json()[0]["id"]

    # 2. Create Chat Session
    sess_res = client.post(
        "/api/v1/chat/sessions",
        json={"paper_id": paper_id, "title": "Paper Chat"},
        headers=auth_headers,
    )
    assert sess_res.status_code == 201
    session_id = sess_res.json()["id"]

    # 3. Send Message with depth='quick'
    msg_res = client.post(
        f"/api/v1/chat/sessions/{session_id}/send",
        json={"content": "What is the primary contribution?", "depth": "quick"},
        headers=auth_headers,
    )
    assert msg_res.status_code == 200
    msg_data = msg_res.json()
    assert msg_data["role"] == "assistant"
    assert len(msg_data["content"]) > 10

    # 4. Fetch Conversation Messages
    list_msgs = client.get(f"/api/v1/chat/sessions/{session_id}/messages", headers=auth_headers)
    assert list_msgs.status_code == 200
    messages = list_msgs.json()
    assert len(messages) >= 2  # user message and assistant reply
