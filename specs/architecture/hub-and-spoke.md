# Hub-and-Spoke Architecture

## Overview

The Pulse Manager is a **spoke** service in Project Beta's hub-and-spoke architecture. The API serves as the central **hub** (control plane) that orchestrates all workflows.

## Architecture Diagram

```
                              API (Hub / Control Plane)
                                        |
              +-------------------------+-------------------------+
              |                         |                         |
              v                         v                         v
     content-design-requests    workflow-events         post-generation-requests
              |                         |                         |
              v                         v                         v
      Content Designer           Pulse Manager            Post Generator
         (spoke)                (this service)               (spoke)
              |                         |                         |
              v                         v                         v
       content-outputs            user-pulses           post-generation-results
              |                         |                         |
              +-----------+-------------+-----------+-------------+
                          |                         |
                          v                         v
                              API (Hub / Control Plane)
                              (aggregates all results)
                                        |
                                        v
                                   Frontend
                              (receives pulses via SSE)
```

## This Service's Role

| Aspect | Description |
|--------|-------------|
| **Role** | Spoke service - transforms events into pulses |
| **Hub** | `project-beta-api` (control plane) |
| **Input** | Receives via Pub/Sub from API only |
| **Output** | Publishes via Pub/Sub to API only |
| **State** | Stateless - no database access |

## Communication Pattern

### Input (from API Hub)

| Topic | Description |
|-------|-------------|
| `workflow-events-{env}` | Workflow progress events from content generation |

### Output (to API Hub / Frontend)

| Topic | Description |
|-------|-------------|
| `user-pulses-{env}` | User-friendly progress pulses for frontend |

## Key Invariants

1. **Pub/Sub In, Pub/Sub Out**: This service communicates ONLY via Pub/Sub
2. **No Direct Service Calls**: NEVER calls other spoke services (Content Designer, Post Generator, etc.)
3. **Stateless Processing**: All context comes in the message (fat message pattern)
4. **Correlation ID Tracking**: Uses `correlation_id` for request tracking
5. **API as Orchestrator**: API handles event aggregation and workflow state

## What This Service Does

- Receives workflow events from API
- Transforms technical events into user-friendly messages
- Calculates progress percentages
- Publishes pulses for frontend consumption

## What This Service Does NOT Do

- Store data in any database
- Call other spoke services directly
- Make HTTP calls to the API
- Track workflow state across requests
- Generate content
- Make decisions about workflow flow

## Anti-Patterns (DO NOT DO)

```python
# WRONG - Direct HTTP call to API
response = requests.post("https://api.matchpointai.com/progress", ...)

# CORRECT - Publish pulse to Pub/Sub
publisher.publish(topic="user-pulses", data=pulse)
```

```python
# WRONG - Querying database for context
campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()

# CORRECT - All context from incoming message
campaign_id = event.campaign_id
```

```python
# WRONG - Calling another spoke service
response = requests.get("https://content-designer.run.app/status")

# CORRECT - Only process incoming events
pulse = calculate_pulse(event)
```

## Related Services

| Service | Role | Topic Relationship |
|---------|------|-------------------|
| `project-beta-api` | Hub (control plane) | Publishes workflow events, receives pulses |
| `project-beta-content-designer` | Spoke | Triggers designer_complete events |
| `project-beta-post-generator` | Spoke | Triggers post_complete events |
| `project-beta-brand-crawler` | Spoke | No direct relationship |
| `project-beta-campaign-publisher` | Spoke | No direct relationship |

## Message Flow Example

```mermaid
sequenceDiagram
    participant API as API (Hub)
    participant PubSub as Pub/Sub
    participant PM as Pulse Manager
    participant FE as Frontend

    API->>PubSub: Publish generation_started
    PubSub->>PM: Deliver event
    PM->>PM: Calculate pulse (0%)
    PM->>PubSub: Publish user-pulse
    PubSub->>API: Deliver pulse
    API->>FE: SSE: Starting...

    Note over PM: Content Designer completes

    API->>PubSub: Publish designer_complete
    PubSub->>PM: Deliver event
    PM->>PM: Calculate pulse (20%)
    PM->>PubSub: Publish user-pulse
    PubSub->>API: Deliver pulse
    API->>FE: SSE: Planning complete...

    loop For each post
        API->>PubSub: Publish post_complete
        PubSub->>PM: Deliver event
        PM->>PM: Calculate pulse (20-95%)
        PM->>PubSub: Publish user-pulse
        PubSub->>API: Deliver pulse
        API->>FE: SSE: Generating (X of Y)
    end

    API->>PubSub: Publish workflow_complete
    PubSub->>PM: Deliver event
    PM->>PM: Calculate pulse (100%)
    PM->>PubSub: Publish user-pulse
    PubSub->>API: Deliver pulse
    API->>FE: SSE: Complete!
```

## Related Specifications

- [Service SPEC](../SPEC.md)
- [Service Invariants](../service/invariants.md)
- [API Hub-and-Spoke](https://github.com/Matchpoint-AI/project-beta-api/blob/main/specs/architecture/hub-and-spoke.md)
- [Infrastructure Hub-and-Spoke](https://github.com/Matchpoint-AI/project-beta/blob/main/specs/hub-and-spoke/SPEC.md)

---

*Last updated: 2026-01-29*
