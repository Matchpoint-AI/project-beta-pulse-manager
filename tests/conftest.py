"""Pytest fixtures and configuration for pulse-manager tests."""

import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Set required environment variables before importing app
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "test-project")


@pytest.fixture
def mock_publisher():
    """Mock the Pub/Sub publisher client."""
    with patch("src.publisher._publisher"):
        # Create a mock publisher
        publisher = MagicMock()
        publisher.topic_path.return_value = "projects/test-project/topics/user-pulses"
        publisher.publish.return_value.result.return_value = "mock-message-id"
        mock_module = patch("src.publisher.get_publisher", return_value=publisher)
        mock_module.start()
        yield publisher
        mock_module.stop()


@pytest.fixture
def client(mock_publisher) -> TestClient:
    """Create a test client for the FastAPI app."""
    from src.main import app

    return TestClient(app)


@pytest.fixture
def sample_workflow_event() -> dict:
    """Sample workflow event for testing."""
    return {
        "correlation_id": "test-correlation-123",
        "event_type": "post_complete",
        "campaign_id": 456,
        "total_posts": 10,
        "posts_complete": 5,
        "timestamp": "2026-01-29T12:00:00Z",
    }


@pytest.fixture
def sample_generation_started_event() -> dict:
    """Sample generation_started event."""
    return {
        "correlation_id": "test-correlation-123",
        "event_type": "generation_started",
        "campaign_id": 456,
        "total_posts": 10,
        "posts_complete": 0,
        "timestamp": "2026-01-29T12:00:00Z",
    }


@pytest.fixture
def sample_designer_complete_event() -> dict:
    """Sample designer_complete event."""
    return {
        "correlation_id": "test-correlation-123",
        "event_type": "designer_complete",
        "campaign_id": 456,
        "total_posts": 10,
        "posts_complete": 0,
        "timestamp": "2026-01-29T12:00:00Z",
    }


@pytest.fixture
def sample_workflow_complete_event() -> dict:
    """Sample workflow_complete event."""
    return {
        "correlation_id": "test-correlation-123",
        "event_type": "workflow_complete",
        "campaign_id": 456,
        "total_posts": 10,
        "posts_complete": 10,
        "timestamp": "2026-01-29T12:00:00Z",
    }


@pytest.fixture
def sample_workflow_failed_event() -> dict:
    """Sample workflow_failed event."""
    return {
        "correlation_id": "test-correlation-123",
        "event_type": "workflow_failed",
        "campaign_id": 456,
        "total_posts": 10,
        "posts_complete": 5,
        "error": "Image generation failed: API timeout",
        "timestamp": "2026-01-29T12:00:00Z",
    }


def create_pubsub_envelope(event: dict) -> dict:
    """Create a Pub/Sub push envelope from an event dict."""
    import base64
    import json

    data = base64.b64encode(json.dumps(event).encode("utf-8")).decode("utf-8")
    return {
        "message": {
            "data": data,
            "messageId": "123456789",
            "publishTime": "2026-01-29T12:00:00Z",
        },
        "subscription": "projects/test-project/subscriptions/workflow-events-push",
    }
