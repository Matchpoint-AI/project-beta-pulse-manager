# CLAUDE.md - AI Agent Instructions for Pulse Manager

This document provides guidance for AI agents working on the pulse manager service.

## Project Overview

This is a **Cloud Run worker service** that transforms internal workflow events into user-friendly progress pulses for the frontend.

**IMPORTANT: This service is a TRANSFORMATION layer. It does NOT generate content.**

The Pulse Manager receives workflow events from the API via Pub/Sub, calculates user-friendly progress percentages and messages, and publishes pulses back to the frontend via another Pub/Sub topic.

## Quick Commands

```bash
# Install dependencies
poetry install

# Run tests (must pass 80% coverage)
poetry run pytest --cov=src --cov-fail-under=80

# Run linting
poetry run ruff check src/ tests/

# Start local server
poetry run uvicorn src.main:app --reload --port 8080

# Build Docker image
docker build -t pulse-manager .
```

## Architecture (Hub-and-Spoke)

```
Pub/Sub (workflow-events) -> FastAPI Endpoint -> Calculate Pulse -> Pub/Sub (user-pulses)
```

### Hub-and-Spoke Architecture

**Pulse Manager (this service):**
- Receives workflow events from API (hub)
- Transforms technical events into user-friendly pulses
- Calculates progress percentages
- Publishes pulses back to Pub/Sub for frontend consumption
- Does NOT generate content
- Does NOT make HTTP calls to other services

**API (hub):**
- Publishes workflow events as content generation progresses
- Subscribes to user-pulses for frontend delivery

### Why Hub-and-Spoke?

1. **Separation of concerns**: Event transformation is isolated
2. **Scalability**: Pulse Manager can scale independently
3. **Reliability**: Frontend progress tracking doesn't impact generation
4. **API as control plane**: API orchestrates the entire workflow

### Key Components

| File | Purpose |
|------|---------|
| `src/main.py` | FastAPI app with `/push` endpoint |
| `src/schemas.py` | Pydantic models for input/output |
| `src/calculator.py` | Progress calculation logic |
| `src/publisher.py` | Pub/Sub publishing |
| `src/config.py` | Environment configuration |

## Testing Guidelines

1. **Always mock `google.cloud.pubsub_v1.PublisherClient`** - Never publish to actual Pub/Sub in tests
2. **Target 80% coverage** - CI will fail if below threshold
3. **Use `pytest-asyncio`** for async test functions
4. **Test each event type** - Ensure all progress calculations are covered

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_CLOUD_PROJECT` | Yes | GCP project ID |
| `USER_PULSES_TOPIC` | No | Output topic (default: `user-pulses`) |
| `PORT` | No | Server port (default: `8080`) |
| `LOG_LEVEL` | No | Logging level (default: `INFO`) |

## Progress Calculation Logic

| Event | Progress | Phase |
|-------|----------|-------|
| `generation_started` | 0% | starting |
| `designer_complete` | 20% | designing |
| `post_complete` | 20-95% | generating |
| `workflow_complete` | 100% | complete |
| `workflow_failed` | current% | failed |

### Post Progress Formula

```python
progress = 20 + (posts_complete / total_posts * 75)
```

This gives:
- 20% baseline after design complete
- 75% spread across all posts
- 5% reserved for final completion

## Noisy Tool Pattern

This service uses the **noisy tool pattern**:
- **NO** silent fallbacks
- **NO** automatic retries at tool level
- **YES** fail loudly with clear error messages
- **YES** propagate errors to orchestrator

Cloud Run + Pub/Sub handles retries via message acknowledgment.

## Message Handling

### ACK vs NACK

- **ACK (200)**: Valid message processed (even if pulse calculation fails)
- **NACK (500)**: Unexpected error - triggers Pub/Sub retry

Malformed messages return 200 to prevent infinite retry loops.

## Deployment

Deployment is managed via Terraform in `project-beta` repo. This repo only builds/publishes Docker images to:
```
us-east1-docker.pkg.dev/matchpoint-ai/services/pulse-manager:{version}
```

## Related Services

| Service | Relationship |
|---------|--------------|
| `project-beta-api` | Hub - publishes workflow events, receives pulses |
| `project-beta-content-designer` | Spoke - its progress triggers workflow events |
| `project-beta-post-generator` | Spoke - its progress triggers workflow events |

## Anti-Patterns (DO NOT DO)

```python
# WRONG - Direct HTTP call to API
response = requests.post("https://api.matchpointai.com/campaigns/123/progress", ...)

# CORRECT - Publish pulse to Pub/Sub
publisher.publish(topic="user-pulses", data=pulse)
```

```python
# WRONG - Silently ignore errors
try:
    pulse = calculate_pulse(event)
except Exception:
    pass  # BAD - silent failure

# CORRECT - Fail loudly
pulse = calculate_pulse(event)  # Let it raise
```

---

*Last updated: 2026-01-29*
