# Pulse Manager Service Specification

## Overview

The Pulse Manager is a spoke service in the content generation pipeline that transforms internal workflow events into user-friendly progress pulses for the frontend.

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

## Service Identity

| Aspect | Value |
|--------|-------|
| **Name** | `pulse-manager` |
| **Type** | Spoke service |
| **Hub** | `project-beta-api` |
| **Runtime** | Cloud Run |
| **Language** | Python 3.11 |
| **Framework** | FastAPI |

## Responsibility

- Subscribes to `workflow-events` topic (Pub/Sub push)
- Transforms technical workflow events into user-friendly progress pulses
- Calculates progress percentages based on event type
- Publishes pulses to `user-pulses` topic for frontend consumption

## Input: WorkflowEvent

Received from API via `workflow-events` topic:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `correlation_id` | string | Yes | Unique workflow identifier |
| `event_type` | enum | Yes | Type of workflow event |
| `campaign_id` | int | Yes | Campaign being processed |
| `total_posts` | int | No | Total posts in campaign (default: 0) |
| `posts_complete` | int | No | Posts completed so far (default: 0) |
| `error` | string | No | Error message (if failed) |
| `timestamp` | string | Yes | ISO timestamp |

### Event Types

| Event | Description | Triggered By |
|-------|-------------|--------------|
| `generation_started` | Workflow initiated | API |
| `designer_complete` | Content Designer finished planning | Content Designer |
| `post_complete` | A post was generated | Post Generator |
| `workflow_complete` | All posts generated successfully | API |
| `workflow_failed` | Workflow encountered an error | Any service |

## Output: UserPulse

Published to `user-pulses` topic:

| Field | Type | Description |
|-------|------|-------------|
| `correlation_id` | string | Unique workflow identifier |
| `campaign_id` | int | Campaign being processed |
| `status` | string | pending, in_progress, completed, failed |
| `progress_pct` | int | 0-100 progress percentage |
| `phase` | string | Current workflow phase |
| `message` | string | User-friendly status message |
| `timestamp` | string | ISO timestamp |

## Progress Calculation

| Event | Progress | Phase | Message |
|-------|----------|-------|---------|
| `generation_started` | 0% | starting | "Starting content generation..." |
| `designer_complete` | 20% | designing | "Planning complete, generating content..." |
| `post_complete` | 20% + (posts_complete/total_posts x 75%) | generating | "Generating content... (X of Y posts)" |
| `workflow_complete` | 100% | complete | "Content generation complete!" |
| `workflow_failed` | current% | failed | "Generation failed: {error}" |

### Progress Formula

```
For post_complete events:
  progress = 20 + floor(posts_complete / total_posts * 75)

Example with 10 total posts:
  - 0 posts complete: 20%
  - 5 posts complete: 20 + floor(5/10 * 75) = 57%
  - 10 posts complete: 20 + floor(10/10 * 75) = 95%

Final completion adds the remaining 5% to reach 100%.
```

## Endpoints

### `GET /health`

Health check endpoint for Cloud Run.

**Response:**
```json
{
  "status": "healthy",
  "service": "pulse-manager"
}
```

### `GET /ready`

Readiness check endpoint.

**Response (200):**
```json
{
  "status": "ready",
  "service": "pulse-manager"
}
```

**Response (503):**
```json
{
  "detail": "GOOGLE_CLOUD_PROJECT not configured"
}
```

### `POST /push`

Pub/Sub push endpoint for receiving workflow events.

**Request:**
```json
{
  "message": {
    "data": "<base64-encoded-workflow-event>",
    "messageId": "123456789",
    "publishTime": "2026-01-29T12:00:00Z"
  },
  "subscription": "projects/project-id/subscriptions/workflow-events-push"
}
```

**Response (200):**
```json
{
  "status": "ok",
  "pulse": {
    "correlation_id": "uuid-string",
    "campaign_id": 123,
    "status": "in_progress",
    "progress_pct": 57,
    "phase": "generating",
    "message": "Generating content... (5 of 10 posts)",
    "timestamp": "2026-01-29T12:00:00Z"
  },
  "message_id": "987654321"
}
```

## Environment Variables

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | Yes | GCP project ID | - |
| `USER_PULSES_TOPIC` | No | Output topic name | `user-pulses` |
| `PORT` | No | Service port | `8080` |
| `LOG_LEVEL` | No | Logging level | `INFO` |

## Deployment

### Cloud Run Configuration

| Setting | Value |
|---------|-------|
| **Memory** | 256Mi |
| **CPU** | 1 |
| **Min Instances** | 0 |
| **Max Instances** | 10 |
| **Timeout** | 60s |
| **Concurrency** | 100 |

### Pub/Sub Subscription

| Setting | Value |
|---------|-------|
| **Topic** | `workflow-events-{env}` |
| **Type** | Push |
| **Endpoint** | `https://pulse-manager-{hash}.run.app/push` |
| **Ack Deadline** | 30s |

## Error Handling

| Scenario | HTTP Status | Pub/Sub Behavior |
|----------|-------------|------------------|
| Valid message processed | 200 | ACK |
| Malformed message | 200 | ACK (no retry) |
| Missing envelope fields | 400 | ACK (no retry) |
| Unexpected error | 500 | NACK (retry) |

### Malformed Message Handling

Malformed messages return 200 to prevent infinite retry loops. The error is logged but the message is acknowledged to remove it from the queue.

## Monitoring

### Key Metrics

| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| `request_latency` | Time to process event | > 1s |
| `error_rate` | Percentage of 5xx responses | > 1% |
| `pubsub_publish_latency` | Time to publish pulse | > 500ms |

### Logging

All logs include:
- `correlation_id` for request tracking
- `campaign_id` for campaign context
- `event_type` for event classification

## Security

- Service uses Workload Identity for GCP authentication
- Pub/Sub push endpoint validates OIDC token
- No secrets stored in code or environment variables
- Service account has minimal required permissions

## Related Documents

- [Hub-and-Spoke Architecture](architecture/hub-and-spoke.md)
- [Service Invariants](service/invariants.md)
- [API Workflow Events](https://github.com/Matchpoint-AI/project-beta-api/blob/main/specs/pubsub/workflow-events.md)

---

*Last updated: 2026-01-29*
