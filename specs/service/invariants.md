# Invariants for Pulse Manager Service

This document defines the hard constraints that MUST NEVER be violated. Use RFC 2119 keywords.

## Hub-and-Spoke Architecture Invariants

Pulse Manager is a **spoke** service in the hub-and-spoke architecture. The API is the **hub**.

1. **HUB-001**: Pulse Manager MUST receive work ONLY via Pub/Sub from the API (hub)
2. **HUB-002**: Pulse Manager MUST send results ONLY via Pub/Sub back to the API
3. **HUB-003**: Pulse Manager MUST NOT communicate directly with other services (Content Designer, Post Generator, etc.)
4. **HUB-004**: Pulse Manager MUST NOT receive messages from any topic except `workflow-events-{env}`
5. **HUB-005**: Pulse Manager MUST NOT publish to any topic except `user-pulses-{env}`

## Service Identity Invariants

6. **SVC-001**: The Pulse Manager MUST NOT contain any AI models or LLM calls
7. **SVC-002**: The Pulse Manager MUST NOT make creative decisions - only transform events
8. **SVC-003**: The Pulse Manager MUST be stateless - no database, no persistent storage
9. **SVC-004**: All required context MUST be provided in the input message (fat message pattern)
10. **SVC-005**: The Pulse Manager MUST NOT call other Project Beta APIs - Pub/Sub only

## Input Message Invariants

11. **INP-001**: Input message MUST contain `correlation_id` (non-empty string)
12. **INP-002**: Input message MUST contain `event_type` (valid EventType enum)
13. **INP-003**: Input message MUST contain `campaign_id` (positive integer)
14. **INP-004**: Input message MUST contain `timestamp` (ISO format string)
15. **INP-005**: `total_posts` MUST be >= 0 if present
16. **INP-006**: `posts_complete` MUST be >= 0 if present
17. **INP-007**: `posts_complete` MUST be <= `total_posts` if both present

## Progress Calculation Invariants

18. **PRG-001**: `generation_started` MUST result in progress_pct = 0
19. **PRG-002**: `designer_complete` MUST result in progress_pct = 20
20. **PRG-003**: `post_complete` MUST result in progress_pct = 20 + floor(posts_complete/total_posts * 75)
21. **PRG-004**: `workflow_complete` MUST result in progress_pct = 100
22. **PRG-005**: `workflow_failed` MUST preserve current progress (not reset to 0)
23. **PRG-006**: progress_pct MUST always be in range [0, 100]
24. **PRG-007**: Progress MUST be monotonically increasing (except for failed status)

## Status Mapping Invariants

25. **STS-001**: `generation_started` MUST map to status = "in_progress"
26. **STS-002**: `designer_complete` MUST map to status = "in_progress"
27. **STS-003**: `post_complete` MUST map to status = "in_progress"
28. **STS-004**: `workflow_complete` MUST map to status = "completed"
29. **STS-005**: `workflow_failed` MUST map to status = "failed"

## Phase Mapping Invariants

30. **PHS-001**: `generation_started` MUST map to phase = "starting"
31. **PHS-002**: `designer_complete` MUST map to phase = "designing"
32. **PHS-003**: `post_complete` MUST map to phase = "generating"
33. **PHS-004**: `workflow_complete` MUST map to phase = "complete"
34. **PHS-005**: `workflow_failed` MUST map to phase = "failed"

## Output Message Invariants

35. **OUT-001**: EVERY valid input event MUST result in a published pulse
36. **OUT-002**: Output pulse MUST preserve `correlation_id` from input unchanged
37. **OUT-003**: Output pulse MUST preserve `campaign_id` from input unchanged
38. **OUT-004**: Output pulse MUST preserve `timestamp` from input unchanged
39. **OUT-005**: Output pulse MUST include `status` (non-empty string)
40. **OUT-006**: Output pulse MUST include `progress_pct` (integer 0-100)
41. **OUT-007**: Output pulse MUST include `phase` (non-empty string)
42. **OUT-008**: Output pulse MUST include `message` (non-empty string)

## Error Handling Invariants

43. **ERR-001**: Malformed messages MUST return HTTP 200 (ACK) - no retry
44. **ERR-002**: Missing envelope fields MUST return HTTP 400 (NACK) - no retry
45. **ERR-003**: Valid messages with processing errors MUST return HTTP 500 (NACK) - retry
46. **ERR-004**: Pub/Sub publish failures MUST propagate as HTTP 500
47. **ERR-005**: Failed events MUST include error detail in message

## Pub/Sub Integration Invariants

48. **PS-001**: Input messages MUST be received from `workflow-events-{env}` topic (from API)
49. **PS-002**: Output messages MUST be published to `user-pulses-{env}` topic (to API)
50. **PS-003**: Messages MUST be ACKed only after pulse is published
51. **PS-004**: NACK MUST be used only for unexpected/recoverable errors
52. **PS-005**: Message processing MUST be idempotent (safe to retry)
53. **PS-006**: Pulse Manager MUST NOT receive messages directly from other spoke services

## Security Invariants

54. **SEC-001**: GCP credentials MUST be read from environment or Workload Identity
55. **SEC-002**: Credentials MUST NOT be logged or included in output messages
56. **SEC-003**: Pub/Sub push endpoint SHOULD validate OIDC token in production

## Performance Invariants

57. **PRF-001**: Total message processing MUST complete within 10 seconds
58. **PRF-002**: Pulse calculation MUST complete within 10 milliseconds
59. **PRF-003**: Pub/Sub publish MUST complete within 5 seconds

## Message Attribute Invariants

60. **ATR-001**: Published messages MUST include `correlation_id` attribute
61. **ATR-002**: Published messages MUST include `campaign_id` attribute (as string)
62. **ATR-003**: Published messages MUST include `status` attribute

---

*Last updated: 2026-01-29*
