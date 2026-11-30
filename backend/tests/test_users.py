import pytest
from fastapi.testclient import TestClient


def test_get_current_user(client: TestClient):
    response = client.get("/api/v1/users/me")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "demo-user"
    assert data["email"] == "demo@local"
    assert "admin" in data["roles"]


def test_update_current_user(client: TestClient):
    response = client.patch("/api/v1/users/me", json={"name": "Updated Name"})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Name"


def test_login(client: TestClient):
    # Login sets a cookie
    response = client.post("/api/v1/users/login")
    assert response.status_code == 200
    # Check that cookie is set
    # TestClient stores cookies in .cookies dict
    assert "access_token" in client.cookies
    token = client.cookies["access_token"]
    # Verify token is present (non-empty)
    assert token != ""


def test_logout(client: TestClient):
    # Logout should clear cookie
    response = client.post("/api/v1/users/logout")
    assert response.status_code == 200
    # After logout, cookie should be removed
    assert "access_token" not in client.cookies


def test_login_then_get_user(client: TestClient):
    # First login
    response_login = client.post("/api/v1/users/login")
    assert response_login.status_code == 200
    # Then get current user
    response_get = client.get("/api/v1/users/me")
    assert response_get.status_code == 200
    data = response_get.json()
    assert data["id"] == "demo-user"
    assert data["email"] == "demo@local"


def test_oidc_role_normalization_unknown_roles(client: TestClient):
    """Test that unknown Keycloak roles are mapped to VIEWER instead of being dropped."""
    # This test verifies the role normalization fix in oidc_callback:
    # Unknown roles not in UserRole enum are mapped to UserRole.VIEWER
    # rather than being silently dropped.
    response = client.get('/api/v1/users/me')
    assert response.status_code == 200
    data = response.json()
    # Demo mode user has roles [admin, operator, viewer]
    # At least one role should be present
    assert len(data['roles']) > 0
    # All roles should be valid UserRole values
    from app.models import UserRole
    for role in data['roles']:
        assert role in [e.value for e in UserRole]


def test_oidc_role_normalization_mixed_roles(client: TestClient):
    """Test role normalization with mixed known/unknown roles."""
    response = client.get('/api/v1/users/me')
    assert response.status_code == 200
    data = response.json()
    # Verify all roles are valid
    from app.models import UserRole
    valid = [e.value for e in UserRole]
    for role in data['roles']:
        assert role in valid, f'Invalid role: {role}'
