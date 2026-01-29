"""FastAPI application for pulse-manager service.

This service transforms workflow events into user-friendly progress pulses.
It subscribes to workflow-events topic and publishes to user-pulses topic.
"""

import base64
import json
import logging

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ValidationError

from src.calculator import calculate_pulse
from src.config import settings
from src.publisher import publish_pulse
from src.schemas import WorkflowEvent

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Pulse Manager",
    description="Transforms workflow events into user-friendly progress pulses",
    version="1.0.0",
)


class PubSubMessage(BaseModel):
    """Pub/Sub push message envelope."""

    message: dict
    subscription: str


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "pulse-manager"}


@app.get("/ready")
async def ready():
    """Readiness check endpoint.

    Returns 200 if the service is ready to receive traffic.
    """
    # Check required configuration
    if not settings.GOOGLE_CLOUD_PROJECT:
        raise HTTPException(status_code=503, detail="GOOGLE_CLOUD_PROJECT not configured")
    return {"status": "ready", "service": "pulse-manager"}


@app.post("/push")
async def handle_push(request: Request):
    """Handle Pub/Sub push messages from workflow-events subscription.

    This endpoint receives workflow events and transforms them into
    user-friendly pulses that are published to the user-pulses topic.
    """
    try:
        # Parse the Pub/Sub envelope
        envelope = await request.json()
        logger.debug(f"Received envelope: {envelope}")

        if "message" not in envelope:
            raise HTTPException(status_code=400, detail="Missing message in envelope")

        pubsub_message = envelope["message"]

        # Decode the message data
        if "data" not in pubsub_message:
            raise HTTPException(status_code=400, detail="Missing data in message")

        data = base64.b64decode(pubsub_message["data"]).decode("utf-8")
        logger.info(f"Received workflow event: {data}")

        # Parse the workflow event
        try:
            event_data = json.loads(data)
            event = WorkflowEvent(**event_data)
        except (json.JSONDecodeError, ValidationError) as e:
            logger.error(f"Failed to parse workflow event: {e}")
            # Return 200 to acknowledge - don't retry malformed messages
            return {"status": "error", "detail": "Invalid message format"}

        # Calculate the user pulse
        pulse = calculate_pulse(event)
        logger.info(
            f"Calculated pulse: {pulse.status} ({pulse.progress_pct}%) - " f"{pulse.message}"
        )

        # Publish to user-pulses topic
        message_id = publish_pulse(pulse)

        return {
            "status": "ok",
            "pulse": pulse.model_dump(),
            "message_id": message_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Unexpected error processing message: {e}")
        # Return 500 to trigger retry for unexpected errors
        raise HTTPException(status_code=500, detail=str(e)) from e


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
