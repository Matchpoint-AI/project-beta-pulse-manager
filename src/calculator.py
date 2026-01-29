"""Progress calculation logic for transforming workflow events to user pulses."""

from src.schemas import EventType, UserPulse, WorkflowEvent


def calculate_pulse(event: WorkflowEvent) -> UserPulse:
    """Transform a workflow event into a user-friendly pulse.

    Progress calculation:
    - GENERATION_STARTED -> 0%, "Starting content generation..."
    - DESIGNER_COMPLETE -> 20%, "Planning complete, generating content..."
    - POST_COMPLETE -> 20% + (posts_complete/total_posts * 75%),
      "Generating content... (X of Y posts)"
    - WORKFLOW_COMPLETE -> 100%, "Content generation complete!"
    - WORKFLOW_FAILED -> current%, "Generation failed: {error}"
    """
    status: str
    progress_pct: int
    phase: str
    message: str

    match event.event_type:
        case EventType.GENERATION_STARTED:
            status = "in_progress"
            progress_pct = 0
            phase = "starting"
            message = "Starting content generation..."

        case EventType.DESIGNER_COMPLETE:
            status = "in_progress"
            progress_pct = 20
            phase = "designing"
            message = "Planning complete, generating content..."

        case EventType.POST_COMPLETE:
            status = "in_progress"
            phase = "generating"
            # Calculate progress: 20% base + up to 75% for post completion
            if event.total_posts > 0:
                post_progress = int((event.posts_complete / event.total_posts) * 75)
                progress_pct = 20 + post_progress
                message = (
                    f"Generating content... "
                    f"({event.posts_complete} of {event.total_posts} posts)"
                )
            else:
                progress_pct = 20
                message = "Generating content..."

        case EventType.WORKFLOW_COMPLETE:
            status = "completed"
            progress_pct = 100
            phase = "complete"
            message = "Content generation complete!"

        case EventType.WORKFLOW_FAILED:
            status = "failed"
            phase = "failed"
            # Keep current progress on failure
            if event.total_posts > 0 and event.posts_complete > 0:
                post_progress = int((event.posts_complete / event.total_posts) * 75)
                progress_pct = 20 + post_progress
            else:
                progress_pct = 0
            error_detail = event.error or "Unknown error"
            message = f"Generation failed: {error_detail}"

        case _:
            # Fallback for unknown event types
            status = "pending"
            progress_pct = 0
            phase = "unknown"
            message = "Processing..."

    return UserPulse(
        correlation_id=event.correlation_id,
        campaign_id=event.campaign_id,
        status=status,
        progress_pct=progress_pct,
        phase=phase,
        message=message,
        timestamp=event.timestamp,
    )
