import pytest
from uuid import uuid4
from playwright.sync_api import expect
import requests


@pytest.mark.e2e
def test_successful_registration(page, fastapi_server):
    """Test successful user registration through the UI."""

    unique_id = uuid4().hex[:8]

    # Navigate to the registration page
    page.goto(f"{fastapi_server.rstrip('/')}/register")

    # Fill in the registration form
    page.locator("#first_name").fill("Test")
    page.locator("#last_name").fill("User")
    page.locator("#username").fill(f"testuser_{unique_id}")
    page.locator("#email").fill(f"test_{unique_id}@example.com")
    page.locator("#password").fill("SecurePass123!")
    page.locator("#confirm_password").fill("SecurePass123!")

    # Submit the form and verify the API response
    with page.expect_response(
        lambda response: "/auth/register" in response.url
        and response.request.method == "POST"
    ) as response_info:
        page.locator('button[type="submit"]').click()

    assert response_info.value.status == 201

    # Verify the success message
    expect(page.locator("#successMessage")).to_contain_text(
        "Registration successful"
    )

    # Verify redirection to the login page
    expect(page).to_have_url(
        f"{fastapi_server.rstrip('/')}/login"
    )

@pytest.mark.e2e
def test_successful_login(page, fastapi_server):
    """Test successful user login through the UI."""

    base_url = fastapi_server.rstrip("/")
    unique_id = uuid4().hex[:8]

    # Create a test user
    user_data = {
        "first_name": "Test",
        "last_name": "User",
        "username": f"testuser_{unique_id}",
        "email": f"test_{unique_id}@example.com",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    # Register the user through the API
    response = requests.post(
        f"{base_url}/auth/register", json=user_data
    )
    assert response.status_code == 201

    # Navigate to the login page
    page.goto(f"{base_url}/login")

    # Fill in the login form
    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill(user_data["password"])

    # Submit the form and verify the API response
    with page.expect_response(
        lambda response: "/auth/login" in response.url
        and response.request.method == "POST"
    ) as response_info:
        page.locator('button[type="submit"]').click()

    assert response_info.value.status == 200

    # Verify the success message
    expect(page.locator("#successMessage")).to_contain_text(
        "Login successful"
    )

    # Verify redirection to the dashboard
    expect(page).to_have_url(f"{base_url}/dashboard")

    # Verify JWT token is stored in localStorage
    access_token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    assert access_token is not None
    assert len(access_token.split(".")) == 3

@pytest.mark.e2e
def test_registration_short_password(page, fastapi_server):
    """Test registration with a password that is too short."""

    base_url = fastapi_server.rstrip("/")
    unique_id = uuid4().hex[:8]

    # Navigate to the registration page
    page.goto(f"{base_url}/register")

    # Fill in the registration form
    page.locator("#first_name").fill("Test")
    page.locator("#last_name").fill("User")
    page.locator("#username").fill(f"testuser_{unique_id}")
    page.locator("#email").fill(f"test_{unique_id}@example.com")

    # Enter a password shorter than 8 characters
    page.locator("#password").fill("Ab1!")
    page.locator("#confirm_password").fill("Ab1!")

    # Submit the registration form
    page.locator('button[type="submit"]').click()

    # Verify that an error message is displayed
    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text(
        "8 characters"
    )

    # Verify that the user remains on the registration page
    expect(page).to_have_url(f"{base_url}/register")

    # Verify that no success message is displayed
    expect(page.locator("#successAlert")).not_to_be_visible()

@pytest.mark.e2e
def test_login_incorrect_password(page, fastapi_server):
    """Test login with an incorrect password."""

    base_url = fastapi_server.rstrip("/")
    unique_id = uuid4().hex[:8]

    # Create a test user
    user_data = {
        "first_name": "Test",
        "last_name": "User",
        "username": f"testuser_{unique_id}",
        "email": f"test_{unique_id}@example.com",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    # Register the user through the API
    response = requests.post(
        f"{base_url}/auth/register", json=user_data
    )
    assert response.status_code == 201

    # Navigate to the login page
    page.goto(f"{base_url}/login")

    # Enter the correct username but incorrect password
    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill("WrongPass123!")

    # Submit the form and verify the API response
    with page.expect_response(
        lambda response: "/auth/login" in response.url
        and response.request.method == "POST"
    ) as response_info:
        page.locator('button[type="submit"]').click()

    assert response_info.value.status == 401

    # Verify that an error message is displayed
    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text(
        "Invalid username or password"
    )

    # Verify that the user remains on the login page
    expect(page).to_have_url(f"{base_url}/login")

    # Verify that no JWT token is stored
    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None
    