# Local container deployment

The Docker image contains only the runtime dependency manifest, `app/` and `frontend/`. It runs Gunicorn on Linux under UID 10001, rather than Flask's development server. Python 3.13 uses a Debian Bookworm slim base. Direct dependencies are pinned; the base image tag and transitive packages are not immutable locks.

## Demo-only mode (default)

Run from the repository root using Docker Desktop with Linux containers enabled. No API key is necessary. The host port is deliberately bound to loopback, not to the local network.

```powershell
docker build --tag analystai:local .
docker run --detach --name analystai-demo --publish 127.0.0.1:5002:8000 analystai:local
.\.venv\Scripts\python.exe -m scripts.smoke_container
docker exec analystai-demo id -u
docker ps --filter name=analystai-demo
```

Open <http://127.0.0.1:5002/>. The health endpoint should return `provider_configured: false`. The smoke script checks the actual UI, schema, all three fixtures and the expected HTTP 503 when generation is disabled. It aborts before attempting generation if a provider is configured. `docker ps` reports health after the container's first health check. Stop and remove the container with `docker rm -f analystai-demo`.

## Connected mode (optional, paid per request)

Use the existing local `.env` (copy `.env.example` and enter your own API credentials if needed). Stop the demo container first to free the port.

```powershell
docker rm -f analystai-demo
docker run --detach --name analystai-live --publish 127.0.0.1:5002:8000 --env-file .env analystai:local
Invoke-RestMethod http://127.0.0.1:5002/api/health
```

A configured provider does not verify API credentials, and checking health does not call OpenAI. Never run the demo-only smoke script against the live container. Use fictional or approved non-confidential input for paid generation. Remove the container with `docker rm -f analystai-live` when finished.

The build context excludes `.env`, local IDE settings, test artifacts and Git history. The Docker image never receives an API key at build time. Runtime environment variables can be read by users with access to the Docker daemon (e.g., via inspection); do not share live container configuration or logs. No public connected deployment is supported: authentication, quotas, TLS termination and production monitoring would be required. Gunicorn and non-root execution are hardening measures, not a complete security boundary.

## CI

The container smoke job builds and starts the image in demo mode, performs HTTP checks and verifies UID 10001. It removes the container even on failure. The CI coverage and security jobs remain separate. The dependency audit runs on Linux and therefore includes Gunicorn; a Windows-only audit does not include the platform-conditional server dependency.
