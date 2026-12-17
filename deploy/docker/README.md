# Docker Compose local infrastructure

This folder provides the local infrastructure for BANK-AI-15. The AI service is not
included because it is a later phase.

## Files

- `docker-compose.yml`: PostgreSQL domain database.
- `docker-compose.camunda.yml`: Camunda 8.9 orchestration and connectors.
- `docker-compose.storage.yml`: optional S3-compatible MinIO storage for RawFileStore.
- `docker-compose.keycloak.yml`: optional local Keycloak development instance.

## Primitives and isolation

- The Spring application uses `trer_domain` in the domain PostgreSQL container.
- Camunda uses its own H2 file persisted under the `unit-trer-camunda-data` named
  volume. It does not share the domain database.
- MinIO and Keycloak use separate named volumes.
- The repository, account details, evidence, and secrets must not be stored in
  Camunda process variables. Camunda should receive opaque case IDs and routing data.

## Setup

Copy the template and replace every `change-me` value:

```powershell
Copy-Item .env.example .env
```

Never commit `.env`. It is excluded by the repository `.gitignore`.

Start the domain database:

```powershell
docker compose --env-file .env -f docker-compose.yml up -d
docker compose --env-file .env -f docker-compose.yml ps
```

Start Camunda 8.9:

```powershell
docker compose --env-file .env -f docker-compose.yml -f docker-compose.camunda.yml up -d
```

Camunda services:

- Operate/Tasklist unified UI: `http://127.0.0.1:8088`
- REST: `http://127.0.0.1:8088`
- gRPC: `127.0.0.1:26500`
- Connectors: `http://127.0.0.1:8086`
- Local demo login: `demo` / `demo`

Start optional S3-compatible storage:

```powershell
docker compose --env-file .env -f docker-compose.yml -f docker-compose.storage.yml up -d
```

- API: `http://127.0.0.1:9000`
- Console: `http://127.0.0.1:9001`

Create a RawFileStore bucket manually in the MinIO console or with `mc`. Do not use
bank production credentials or real bank data in local development.

Start optional Keycloak:

```powershell
docker compose --env-file .env -f docker-compose.yml -f docker-compose.keycloak.yml up -d
```

- Admin console: `http://127.0.0.1:8180`
- Management health: `http://127.0.0.1:9002/health`

Keycloak is prepared as a local development IdP only. Bank OIDC discovery, redirect
URIs, client secrets, user federation, and Camunda Identity integration require the
bank environment and a final security design.

## Run the Spring backend outside Docker

From `backend/trer-backend`:

```powershell
$env:DB_URL="jdbc:postgresql://127.0.0.1:5432/trer_domain"
$env:DB_USERNAME="trer_app"
$env:DB_PASSWORD="<the app password from .env>"
$env:FLYWAY_ENABLED="true"
.\mvnw.cmd spring-boot:run
```

Flyway migrations belong in `backend/trer-backend/src/main/resources/db/migration`.

To run the backend inside Docker, add a Dockerfile and a backend service/profile
after the application's runtime contract is stable. The infrastructure Compose files
do not block independent backend execution.

## Logs and checks

```powershell
docker compose --env-file .env -f docker-compose.yml ps
docker compose --env-file .env -f docker-compose.yml logs --follow postgres

docker compose --env-file .env -f docker-compose.yml -f docker-compose.camunda.yml ps
docker compose --env-file .env -f docker-compose.yml -f docker-compose.camunda.yml logs --follow
```

Check PostgreSQL from the host:

```powershell
docker exec unit-trer-postgres pg_isready -U trer_admin -d trer_domain
```

Check the domain connection through the application:

```powershell
$env:DB_PASSWORD="<the app password from .env>"
Invoke-RestMethod http://127.0.0.1:8080/actuator/health
```

## Stop and reset

Stop containers without deleting data:

```powershell
docker compose --env-file .env -f docker-compose.yml -f docker-compose.camunda.yml down
docker compose --env-file .env -f docker-compose.storage.yml down
docker compose --env-file .env -f docker-compose.keycloak.yml down
```

Reset named volumes only when synthetic development data can be destroyed:

```powershell
docker compose --env-file .env -f docker-compose.yml down -v
docker compose --env-file .env -f docker-compose.camunda.yml down -v
docker compose --env-file .env -f docker-compose.storage.yml down -v
docker compose --env-file .env -f docker-compose.keycloak.yml down -v
docker volume rm unit-trer-postgres-data unit-trer-camunda-runtime unit-trer-camunda-data unit-trer-minio-data unit-trer-keycloak-data
```
