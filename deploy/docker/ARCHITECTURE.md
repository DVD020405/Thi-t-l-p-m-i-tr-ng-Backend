# BANK-AI-15 Docker infrastructure decisions

## Implemented

- Domain PostgreSQL 17 is a separate service with a named volume and a separate
  application role.
- Spring Boot and Flyway receive database settings through environment variables.
- Camunda 8.9.29 and its connectors 8.9.20 are split into an independent Compose file.
  Camunda persistence uses named H2 volumes and is not shared with domain PostgreSQL.
- Camunda exposes REST, gRPC, monitoring, and connectors only on loopback in local
  development.
- MinIO is prepared as an optional S3-compatible RawFileStore service using a pinned
  image and a named volume.
- Keycloak is prepared as an optional local development IdP using a pinned image.
- Synthetic/demo credentials and configuration are kept in `.env.example`; `.env`
  is gitignored.

## Architecture constraints

- Domain records, evidence, raw files, and decision records remain outside Camunda.
- Camunda process variables must contain only opaque case IDs, versions, and minimal
  routing values.
- No real transaction or identity data is included in migrations or local services.
- The Python AI service is not deployed in this phase.

## Not yet implemented

- The repository does not contain the referenced SRS or UNIT RFP files, so service
  boundaries and bank-specific deployment requirements cannot be verified against
  source documents.
- Camunda and bank OIDC Identity integration require final client, redirect URI,
  issuer, audience, and authorization policy information.
- RawFileStore requires the final bucket policy, KMS/encryption strategy, retention
  policy, object naming, and S3 endpoint configuration.
- Production PostgreSQL, TLS, secrets management, observability, and network policies
  require the bank infrastructure and license review.
- Camunda licensing and paid component availability were not assumed. The local
  lightweight H2 configuration and connectors use public local-development components.
