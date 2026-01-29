"""Input and output message schemas for pulse-manager."""

from enum import Enum

from pydantic import BaseModel


class EventType(str, Enum):
    """Types of workflow events received from API."""

    GENERATION_STARTED = "generation_started"
    DESIGNER_COMPLETE = "designer_complete"
    POST_COMPLETE = "post_complete"
    WORKFLOW_COMPLETE = "workflow_complete"
    WORKFLOW_FAILED = "workflow_failed"


class WorkflowEvent(BaseModel):
    """Input schema for workflow events from API."""

    correlation_id: str
    event_type: EventType
    campaign_id: int
    total_posts: int = 0
    posts_complete: int = 0
    error: str | None = None
    timestamp: str


class UserPulse(BaseModel):
    """Output schema for user-friendly progress pulses."""

    correlation_id: str
    campaign_id: int
    status: str  # pending, in_progress, completed, failed
    progress_pct: int
    phase: str
    message: str
    timestamp: str
