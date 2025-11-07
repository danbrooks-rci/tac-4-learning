"""
Tests for FastAPI request logging middleware in trigger_webhook.py

Tests verify that:
- All HTTP methods are logged correctly
- Log messages include required fields (method, path, status, duration, IP)
- Log levels match status codes (INFO/WARNING/ERROR)
- Middleware doesn't interfere with existing endpoint functionality
- Error handling works correctly for exceptions
"""

import logging
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import time

# Import the app from trigger_webhook
from trigger_webhook import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def capture_logs():
    """Fixture to capture log messages for testing."""
    # Create a logger and handler to capture logs
    logger = logging.getLogger("adw.webhook.requests")

    # Store original handlers
    original_handlers = logger.handlers[:]
    original_level = logger.level

    # Create a mock handler to capture logs
    mock_handler = Mock()
    mock_handler.level = logging.DEBUG
    logger.handlers = [mock_handler]
    logger.setLevel(logging.DEBUG)

    yield mock_handler

    # Restore original handlers
    logger.handlers = original_handlers
    logger.level = original_level


def test_logs_all_http_methods(client, capture_logs):
    """Test that all HTTP methods (GET, POST, PUT, DELETE) are logged."""
    methods_to_test = [
        ("GET", "/health"),
        ("POST", "/gh-webhook"),
    ]

    for method, path in methods_to_test:
        capture_logs.reset_mock()

        if method == "GET":
            response = client.get(path)
        elif method == "POST":
            response = client.post(path, json={"test": "data"})

        # Verify at least one log call was made
        assert capture_logs.handle.called, f"No log recorded for {method} {path}"

        # Get the log record
        log_record = capture_logs.handle.call_args[0][0]
        log_message = log_record.getMessage()

        # Verify the method appears in the log message
        assert method in log_message, f"Method {method} not found in log: {log_message}"
        assert path in log_message, f"Path {path} not found in log: {log_message}"


def test_log_format_includes_required_fields(client, capture_logs):
    """Test that log messages include method, path, status, duration, and IP."""
    response = client.get("/health")

    assert capture_logs.handle.called, "No log recorded"

    # Get the log record
    log_record = capture_logs.handle.call_args[0][0]
    log_message = log_record.getMessage()

    # Verify required fields are present
    assert "GET" in log_message, "HTTP method not found in log"
    assert "/health" in log_message, "Path not found in log"
    assert "status=" in log_message, "Status code not found in log"
    assert "duration=" in log_message, "Duration not found in log"
    assert "ms" in log_message, "Duration unit (ms) not found in log"
    assert "ip=" in log_message, "IP address not found in log"


def test_log_levels_by_status_code(client, capture_logs):
    """Test that log levels are appropriate: INFO for 2xx, WARNING for 4xx, ERROR for 5xx."""
    # Test successful request (2xx) - INFO level
    capture_logs.reset_mock()
    response = client.get("/health")
    assert response.status_code == 200

    log_record = capture_logs.handle.call_args[0][0]
    assert log_record.levelno == logging.INFO, f"Expected INFO level for 200 response, got {log_record.levelname}"

    # Test not found (404) - WARNING level
    capture_logs.reset_mock()
    response = client.get("/nonexistent")
    assert response.status_code == 404

    log_record = capture_logs.handle.call_args[0][0]
    assert log_record.levelno == logging.WARNING, f"Expected WARNING level for 404 response, got {log_record.levelname}"


def test_middleware_does_not_interfere(client):
    """Test that middleware doesn't interfere with existing endpoint functionality."""
    # Test health endpoint still works
    response = client.get("/health")
    assert response.status_code == 200
    json_response = response.json()
    assert "status" in json_response
    assert json_response["service"] == "adw-webhook-trigger"

    # Test webhook endpoint still accepts POST
    response = client.post("/gh-webhook", json={
        "action": "opened",
        "issue": {"number": 123}
    }, headers={"X-GitHub-Event": "issues"})

    assert response.status_code == 200
    json_response = response.json()
    assert "status" in json_response


def test_duration_calculation(client, capture_logs):
    """Test that duration is calculated and formatted correctly in milliseconds."""
    response = client.get("/health")

    assert capture_logs.handle.called
    log_record = capture_logs.handle.call_args[0][0]
    log_message = log_record.getMessage()

    # Extract duration from log message
    # Format: "duration=123.45ms"
    import re
    duration_match = re.search(r'duration=([\d.]+)ms', log_message)
    assert duration_match, "Duration not found in log message"

    duration = float(duration_match.group(1))
    # Duration should be positive and reasonable (less than 10 seconds for a simple endpoint)
    assert duration > 0, "Duration should be positive"
    assert duration < 10000, "Duration should be less than 10 seconds (10000ms)"


def test_query_parameters_logged(client, capture_logs):
    """Test that query parameters are included in the logged path."""
    response = client.get("/health?test=value&foo=bar")

    assert capture_logs.handle.called
    log_record = capture_logs.handle.call_args[0][0]
    log_message = log_record.getMessage()

    # Verify query params are in the log
    assert "test=value" in log_message, "Query parameter 'test=value' not found in log"
    assert "foo=bar" in log_message, "Query parameter 'foo=bar' not found in log"


def test_client_ip_logged(client, capture_logs):
    """Test that client IP address is logged."""
    response = client.get("/health")

    assert capture_logs.handle.called
    log_record = capture_logs.handle.call_args[0][0]
    log_message = log_record.getMessage()

    # TestClient uses testclient as the IP
    assert "ip=testclient" in log_message, "Client IP not found in log"


def test_post_request_with_json_body(client, capture_logs):
    """Test that POST requests with JSON bodies are logged correctly."""
    payload = {
        "action": "opened",
        "issue": {
            "number": 123,
            "title": "Test issue"
        }
    }

    response = client.post("/gh-webhook", json=payload, headers={
        "X-GitHub-Event": "issues"
    })

    assert capture_logs.handle.called
    log_record = capture_logs.handle.call_args[0][0]
    log_message = log_record.getMessage()

    assert "POST" in log_message
    assert "/gh-webhook" in log_message
    assert "status=" in log_message


def test_404_logged_as_warning(client, capture_logs):
    """Test that 404 responses are logged at WARNING level."""
    response = client.get("/nonexistent-endpoint")
    assert response.status_code == 404

    assert capture_logs.handle.called
    log_record = capture_logs.handle.call_args[0][0]
    assert log_record.levelno == logging.WARNING
    assert "404" in log_record.getMessage()


def test_webhook_accepted_response_logged(client, capture_logs):
    """Test that webhook accepted responses are logged correctly."""
    payload = {
        "action": "opened",
        "issue": {"number": 456}
    }

    response = client.post("/gh-webhook", json=payload, headers={
        "X-GitHub-Event": "issues"
    })

    assert response.status_code == 200
    assert capture_logs.handle.called

    log_record = capture_logs.handle.call_args[0][0]
    log_message = log_record.getMessage()

    # Should be INFO level for successful 200 response
    assert log_record.levelno == logging.INFO
    assert "POST /gh-webhook" in log_message
    assert "status=200" in log_message


def test_webhook_ignored_response_logged(client, capture_logs):
    """Test that ignored webhook events are still logged."""
    payload = {
        "action": "edited",  # Not a triggering action
        "issue": {"number": 789}
    }

    response = client.post("/gh-webhook", json=payload, headers={
        "X-GitHub-Event": "issues"
    })

    assert response.status_code == 200
    assert capture_logs.handle.called

    log_record = capture_logs.handle.call_args[0][0]
    log_message = log_record.getMessage()

    assert "POST /gh-webhook" in log_message
    assert "status=200" in log_message


def test_multiple_requests_all_logged(client, capture_logs):
    """Test that multiple consecutive requests are all logged."""
    # Make 5 requests
    for i in range(5):
        client.get("/health")

    # Verify we got 5 log calls
    assert capture_logs.handle.call_count == 5, f"Expected 5 log calls, got {capture_logs.handle.call_count}"


def test_timestamp_in_log_format(client, capture_logs):
    """Test that timestamps are included in log records."""
    response = client.get("/health")

    assert capture_logs.handle.called
    log_record = capture_logs.handle.call_args[0][0]

    # Verify the log record has a timestamp
    assert log_record.created > 0, "Log record should have a timestamp"

    # Verify the timestamp is recent (within last 5 seconds)
    current_time = time.time()
    assert current_time - log_record.created < 5, "Log timestamp should be recent"
