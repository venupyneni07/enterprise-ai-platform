# Container Orchestration Strategy

## Status
Proposed - Day 20

## Decision
- Evaluate ECS Fargate for stateless API services.
- Evaluate EKS for complex AI and GPU workloads.
- Use managed services for production stateful data.
- Avoid operating both orchestrators without
  justified workload requirements.

## Verified ECS Capabilities
- Digest-pinned container deployment
- Scoped execution role and permissions boundary
- Secrets Manager injection
- Service desired-state reconciliation
- ALB target registration and readiness checks
- Centralized CloudWatch logging

## Production Requirements
- Independent backend scaling and persistence
- Multi-AZ application availability
- HTTPS and application authentication
- Automated deployment security gates
- Dependency-aware startup validation

## Known Limitations
- Single-task disposable backend architecture
- Unresolved image vulnerability findings
- S3Mock cold-start timeout risk
- Terraform reconciliation pending
- EKS architecture not yet practically validated
