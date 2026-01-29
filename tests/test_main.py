"""Tests for the main FastAPI application."""

import base64

from fastapi.testclient import TestClient

from tests.conftest import create_pubsub_envelope


class TestHealthEndpoint:
    """Tests for the /health endpoint."""

    def test_health_returns_healthy(self, client: TestClient):
        """Health endpoint should return healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "pulse-manager"


class TestReadyEndpoint:
    """Tests for the /ready endpoint."""

    def test_ready_returns_ready_when_configured(self, client: TestClient):
        """Ready endpoint should return ready when configured."""
        response = client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["service"] == "pulse-manager"


class TestPushEndpoint:
    """Tests for the /push endpoint."""

    def test_push_generation_started(
        self, client: TestClient, sample_generation_started_event: dict
    ):
        """Push endpoint should handle generation_started events."""
        envelope = create_pubsub_envelope(sample_generation_started_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["pulse"]["status"] == "in_progress"
        assert data["pulse"]["progress_pct"] == 0
        assert data["pulse"]["phase"] == "starting"
        assert data["pulse"]["message"] == "Starting content generation..."

    def test_push_designer_complete(
        self, client: TestClient, sample_designer_complete_event: dict
    ):
        """Push endpoint should handle designer_complete events."""
        envelope = create_pubsub_envelope(sample_designer_complete_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["pulse"]["status"] == "in_progress"
        assert data["pulse"]["progress_pct"] == 20
        assert data["pulse"]["phase"] == "designing"
        assert data["pulse"]["message"] == "Planning complete, generating content..."

    def test_push_post_complete(self, client: TestClient, sample_workflow_event: dict):
        """Push endpoint should handle post_complete events."""
        envelope = create_pubsub_envelope(sample_workflow_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["pulse"]["status"] == "in_progress"
        # 20 + (5/10 * 75) = 20 + 37.5 = 57
        assert data["pulse"]["progress_pct"] == 57
        assert data["pulse"]["phase"] == "generating"
        assert "5 of 10 posts" in data["pulse"]["message"]

    def test_push_workflow_complete(
        self, client: TestClient, sample_workflow_complete_event: dict
    ):
        """Push endpoint should handle workflow_complete events."""
        envelope = create_pubsub_envelope(sample_workflow_complete_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["pulse"]["status"] == "completed"
        assert data["pulse"]["progress_pct"] == 100
        assert data["pulse"]["phase"] == "complete"
        assert data["pulse"]["message"] == "Content generation complete!"

    def test_push_workflow_failed(
        self, client: TestClient, sample_workflow_failed_event: dict
    ):
        """Push endpoint should handle workflow_failed events."""
        envelope = create_pubsub_envelope(sample_workflow_failed_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["pulse"]["status"] == "failed"
        assert data["pulse"]["phase"] == "failed"
        assert "Image generation failed" in data["pulse"]["message"]

    def test_push_preserves_correlation_id(
        self, client: TestClient, sample_workflow_event: dict
    ):
        """Push endpoint should preserve correlation_id in output."""
        envelope = create_pubsub_envelope(sample_workflow_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["pulse"]["correlation_id"] == sample_workflow_event["correlation_id"]

    def test_push_preserves_campaign_id(
        self, client: TestClient, sample_workflow_event: dict
    ):
        """Push endpoint should preserve campaign_id in output."""
        envelope = create_pubsub_envelope(sample_workflow_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["pulse"]["campaign_id"] == sample_workflow_event["campaign_id"]

    def test_push_preserves_timestamp(
        self, client: TestClient, sample_workflow_event: dict
    ):
        """Push endpoint should preserve timestamp in output."""
        envelope = create_pubsub_envelope(sample_workflow_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert data["pulse"]["timestamp"] == sample_workflow_event["timestamp"]

    def test_push_missing_message_returns_400(self, client: TestClient):
        """Push endpoint should return 400 for missing message."""
        response = client.post("/push", json={"subscription": "test"})
        assert response.status_code == 400
        assert "Missing message" in response.json()["detail"]

    def test_push_missing_data_returns_400(self, client: TestClient):
        """Push endpoint should return 400 for missing data."""
        response = client.post(
            "/push",
            json={
                "message": {"messageId": "123"},
                "subscription": "test",
            },
        )
        assert response.status_code == 400
        assert "Missing data" in response.json()["detail"]

    def test_push_malformed_json_returns_200(self, client: TestClient):
        """Push endpoint should return 200 for malformed JSON (ACK, no retry)."""
        envelope = {
            "message": {
                "data": base64.b64encode(b"not valid json").decode("utf-8"),
                "messageId": "123",
            },
            "subscription": "test",
        }
        response = client.post("/push", json=envelope)
        # Returns 200 to acknowledge and prevent retry
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"
        assert "Invalid message format" in data["detail"]

    def test_push_invalid_event_type_returns_200(self, client: TestClient):
        """Push endpoint should return 200 for invalid event type (ACK, no retry)."""
        event = {
            "correlation_id": "test-123",
            "event_type": "invalid_event_type",
            "campaign_id": 456,
            "timestamp": "2026-01-29T12:00:00Z",
        }
        envelope = create_pubsub_envelope(event)
        response = client.post("/push", json=envelope)
        # Returns 200 to acknowledge and prevent retry
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"

    def test_push_returns_message_id(
        self, client: TestClient, sample_workflow_event: dict
    ):
        """Push endpoint should return the published message ID."""
        envelope = create_pubsub_envelope(sample_workflow_event)
        response = client.post("/push", json=envelope)
        assert response.status_code == 200
        data = response.json()
        assert "message_id" in data
        assert data["message_id"] == "mock-message-id"
