"""Pub/Sub publisher for user pulses."""

import json
import logging

from google.cloud import pubsub_v1

from src.config import settings
from src.schemas import UserPulse

logger = logging.getLogger(__name__)

# Publisher client (lazy initialization)
_publisher: pubsub_v1.PublisherClient | None = None


def get_publisher() -> pubsub_v1.PublisherClient:
    """Get or create the Pub/Sub publisher client."""
    global _publisher
    if _publisher is None:
        _publisher = pubsub_v1.PublisherClient()
    return _publisher


def publish_pulse(pulse: UserPulse) -> str:
    """Publish a user pulse to the user-pulses topic.

    Args:
        pulse: The UserPulse to publish

    Returns:
        The message ID of the published message
    """
    publisher = get_publisher()
    topic_path = publisher.topic_path(settings.GOOGLE_CLOUD_PROJECT, settings.USER_PULSES_TOPIC)

    # Serialize pulse to JSON
    data = json.dumps(pulse.model_dump()).encode("utf-8")

    # Publish with attributes for filtering
    future = publisher.publish(
        topic_path,
        data,
        correlation_id=pulse.correlation_id,
        campaign_id=str(pulse.campaign_id),
        status=pulse.status,
    )

    message_id = future.result()
    logger.info(
        f"Published pulse for campaign {pulse.campaign_id}: "
        f"{pulse.status} ({pulse.progress_pct}%) - {message_id}"
    )

    return message_id
