import pytest

def test_user_registration_success(client):
    """Tests successful user registration."""
    payload = {
        "email": "new_scholar@university.edu",
        "password": "Password123!",
        "full_name": "New Scholar",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "new_scholar@university.edu"
    assert data["user"]["full_name"] == "New Scholar"
    assert "id" in data["user"]

def test_user_registration_duplicate_email(client, test_user):
    """Tests that registering with an existing email fails."""
    payload = {
        "email": test_user.email,
        "password": "AnotherPassword123!",
        "full_name": "Duplicate User",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"].lower()

def test_user_login_success(client, test_user):
    """Tests successful login with correct credentials."""
    login_data = {
        "email": test_user.email,
        "password": "StrongTestPassword123!",
    }
    response = client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == test_user.email

def test_user_login_invalid_password(client, test_user):
    """Tests login failure with wrong password."""
    login_data = {
        "email": test_user.email,
        "password": "WrongPassword!",
    }
    response = client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 401
    assert "invalid" in response.json()["detail"].lower()
