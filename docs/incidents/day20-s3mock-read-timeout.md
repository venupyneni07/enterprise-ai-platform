# Day 20 - S3Mock Read Timeout Incident

## Status
Recovered. Root cause probable, not confirmed.

## Impact
One observed HTTP 503 from /health/backends.
API liveness and readiness remained healthy
during the preceding checks.

## Evidence
- Incident: 2026-11-28 10:23:07 IST
- Error: objectstore ReadTimeoutError
- S3 read timeout: 3 seconds
- Aggregate dependency deadline: 5 seconds
- CPU maximum during incident minute: 6.80%
- Memory maximum during incident minute: 8.98%
- Storage initialization: 10:23:04.321 IST
- Initial bucket creation: 10:23:06.672 IST

## Probable Root Cause
Lazy object storage initialization exceeded the
configured read timeout. The favicon health check
did not validate bucket-level readiness.

## Recovery
Five subsequent requests returned HTTP 200.
All backend dependencies were healthy.
Average response time: approximately 283 ms.
No restart, redeployment or timeout change.

## Preventive Actions
- Implement storage operation-based startup checks.
- Reproduce cold-start initialization behaviour.
- Monitor per-container resource utilization.
- Retain bounded dependency timeouts.

## Limitations
Container-level CPU and JVM telemetry unavailable.
Exact causal mechanism not independently reproduced.
