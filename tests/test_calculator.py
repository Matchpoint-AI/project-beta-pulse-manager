"""Tests for the progress calculator."""

from src.calculator import calculate_pulse
from src.schemas import EventType, WorkflowEvent


class TestCalculatePulse:
    """Tests for the calculate_pulse function."""

    def test_generation_started_returns_zero_progress(self):
        """generation_started should return 0% progress."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.GENERATION_STARTED,
            campaign_id=456,
            total_posts=10,
            posts_complete=0,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.progress_pct == 0
        assert pulse.status == "in_progress"
        assert pulse.phase == "starting"
        assert pulse.message == "Starting content generation..."

    def test_designer_complete_returns_twenty_percent(self):
        """designer_complete should return 20% progress."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.DESIGNER_COMPLETE,
            campaign_id=456,
            total_posts=10,
            posts_complete=0,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.progress_pct == 20
        assert pulse.status == "in_progress"
        assert pulse.phase == "designing"
        assert pulse.message == "Planning complete, generating content..."

    def test_post_complete_calculates_progress_correctly(self):
        """post_complete should calculate progress based on posts completed."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.POST_COMPLETE,
            campaign_id=456,
            total_posts=10,
            posts_complete=5,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        # 20 + (5/10 * 75) = 20 + 37.5 = 57
        assert pulse.progress_pct == 57
        assert pulse.status == "in_progress"
        assert pulse.phase == "generating"
        assert "5 of 10 posts" in pulse.message

    def test_post_complete_with_all_posts_returns_95(self):
        """post_complete with all posts done should return 95%."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.POST_COMPLETE,
            campaign_id=456,
            total_posts=10,
            posts_complete=10,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        # 20 + (10/10 * 75) = 20 + 75 = 95
        assert pulse.progress_pct == 95
        assert pulse.status == "in_progress"
        assert pulse.phase == "generating"

    def test_post_complete_with_zero_total_posts(self):
        """post_complete with zero total_posts should handle gracefully."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.POST_COMPLETE,
            campaign_id=456,
            total_posts=0,
            posts_complete=0,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.progress_pct == 20
        assert pulse.message == "Generating content..."

    def test_workflow_complete_returns_100_percent(self):
        """workflow_complete should return 100% progress."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.WORKFLOW_COMPLETE,
            campaign_id=456,
            total_posts=10,
            posts_complete=10,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.progress_pct == 100
        assert pulse.status == "completed"
        assert pulse.phase == "complete"
        assert pulse.message == "Content generation complete!"

    def test_workflow_failed_preserves_progress(self):
        """workflow_failed should preserve current progress."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.WORKFLOW_FAILED,
            campaign_id=456,
            total_posts=10,
            posts_complete=5,
            error="API timeout",
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        # Should preserve progress: 20 + (5/10 * 75) = 57
        assert pulse.progress_pct == 57
        assert pulse.status == "failed"
        assert pulse.phase == "failed"
        assert "API timeout" in pulse.message

    def test_workflow_failed_with_no_progress(self):
        """workflow_failed with no posts should return 0% progress."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.WORKFLOW_FAILED,
            campaign_id=456,
            total_posts=10,
            posts_complete=0,
            error="Designer failed",
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.progress_pct == 0
        assert pulse.status == "failed"

    def test_workflow_failed_with_no_error_message(self):
        """workflow_failed with no error should use default message."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.WORKFLOW_FAILED,
            campaign_id=456,
            total_posts=10,
            posts_complete=0,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.status == "failed"
        assert "Unknown error" in pulse.message

    def test_correlation_id_preserved(self):
        """correlation_id should be preserved from input to output."""
        event = WorkflowEvent(
            correlation_id="my-unique-correlation-id",
            event_type=EventType.GENERATION_STARTED,
            campaign_id=456,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.correlation_id == "my-unique-correlation-id"

    def test_campaign_id_preserved(self):
        """campaign_id should be preserved from input to output."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.GENERATION_STARTED,
            campaign_id=789,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.campaign_id == 789

    def test_timestamp_preserved(self):
        """timestamp should be preserved from input to output."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.GENERATION_STARTED,
            campaign_id=456,
            timestamp="2026-01-29T15:30:00Z",
        )
        pulse = calculate_pulse(event)
        assert pulse.timestamp == "2026-01-29T15:30:00Z"


class TestProgressCalculationEdgeCases:
    """Edge case tests for progress calculation."""

    def test_single_post_complete(self):
        """Single post campaign should calculate progress correctly."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.POST_COMPLETE,
            campaign_id=456,
            total_posts=1,
            posts_complete=1,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        # 20 + (1/1 * 75) = 95
        assert pulse.progress_pct == 95

    def test_large_campaign_progress(self):
        """Large campaign should calculate progress correctly."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.POST_COMPLETE,
            campaign_id=456,
            total_posts=100,
            posts_complete=50,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        # 20 + (50/100 * 75) = 20 + 37.5 = 57
        assert pulse.progress_pct == 57

    def test_progress_rounds_down(self):
        """Progress should round down (floor) for partial values."""
        event = WorkflowEvent(
            correlation_id="test-123",
            event_type=EventType.POST_COMPLETE,
            campaign_id=456,
            total_posts=3,
            posts_complete=1,
            timestamp="2026-01-29T12:00:00Z",
        )
        pulse = calculate_pulse(event)
        # 20 + floor(1/3 * 75) = 20 + floor(25) = 45
        assert pulse.progress_pct == 45
