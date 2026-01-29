# Pulse Manager Service

Transforms workflow events into user-friendly progress pulses for the Project Beta frontend.

## Overview

The Pulse Manager is a spoke service in Project Beta's hub-and-spoke architecture. It receives workflow events from the API via Pub/Sub and transforms them into user-friendly progress pulses that are consumed by the frontend for real-time progress display.

## Architecture

```
API (control plane)
        |
        v
workflow-events topic
        |
        v
+-------------------+
|   Pulse Manager   |
|  (this service)   |
+-------------------+
        |
        v
user-pulses topic
        |
        v
Frontend (via SSE/WebSocket)
```

## Quick Start

### Prerequisites

- Python 3.11+
- Poetry
- Google Cloud SDK (for Pub/Sub emulator or credentials)

### Installation

```bash
# Install dependencies
poetry install

# Run tests
poetry run pytest

# Start local server
poetry run uvicorn src.main:app --reload --port 8080

# Build Docker image
docker build -t pulse-manager .
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | (required) |
| `USER_PULSES_TOPIC` | Output topic name | `user-pulses` |
| `PORT` | Service port | `8080` |
| `LOG_LEVEL` | Logging level | `INFO` |

## API Endpoints

### `GET /health`

Health check endpoint for Cloud Run.

```bash
curl http://localhost:8080/health
```

### `POST /push`

Pub/Sub push endpoint for receiving workflow events.

## Input: WorkflowEvent

Received from API via `workflow-events` topic:

```json
{
  "correlation_id": "uuid-string",
  "event_type": "post_complete",
  "campaign_id": 123,
  "total_posts": 10,
  "posts_complete": 5,
  "timestamp": "2026-01-29T12:00:00Z"
}
```

### Event Types

| Event | Description |
|-------|-------------|
| `generation_started` | Workflow initiated |
| `designer_complete` | Content Designer finished planning |
| `post_complete` | A post was generated |
| `workflow_complete` | All posts generated successfully |
| `workflow_failed` | Workflow encountered an error |

## Output: UserPulse

Published to `user-pulses` topic:

```json
{
  "correlation_id": "uuid-string",
  "campaign_id": 123,
  "status": "in_progress",
  "progress_pct": 57,
  "phase": "generating",
  "message": "Generating content... (5 of 10 posts)",
  "timestamp": "2026-01-29T12:00:00Z"
}
```

## Progress Calculation

| Event | Progress | Message |
|-------|----------|---------|
| `generation_started` | 0% | "Starting content generation..." |
| `designer_complete` | 20% | "Planning complete, generating content..." |
| `post_complete` | 20% + (posts_complete/total_posts x 75%) | "Generating content... (X of Y posts)" |
| `workflow_complete` | 100% | "Content generation complete!" |
| `workflow_failed` | current% | "Generation failed: {error}" |

## Development

### Running Tests

```bash
# Run all tests with coverage
poetry run pytest

# Run specific test file
poetry run pytest tests/test_calculator.py

# Run with verbose output
poetry run pytest -v
```

### Linting

```bash
# Check for linting issues
poetry run ruff check src/ tests/

# Fix auto-fixable issues
poetry run ruff check --fix src/ tests/
```

### Building Docker Image

```bash
docker build -t pulse-manager .
docker run -p 8080:8080 \
  -e GOOGLE_CLOUD_PROJECT=your-project \
  pulse-manager
```

## Deployment

Deployed to Cloud Run with a Pub/Sub push subscription from `workflow-events` topic pointing to the `/push` endpoint.

See [specs/SPEC.md](specs/SPEC.md) for detailed specifications.

## Related Services

| Service | Role | Relationship |
|---------|------|--------------|
| `project-beta-api` | Hub (control plane) | Publishes workflow events |
| `project-beta-content-designer` | Spoke | Generates content (triggers events) |
| `project-beta-post-generator` | Spoke | Generates posts (triggers events) |

## License

Proprietary - Matchpoint AI
