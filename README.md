# Financial Operations Platform

An enterprise-grade financial operations and executive support platform built around clear domain boundaries, domain events, and room to grow into CQRS and event-sourced workflows.

## Architecture

Layers are intended to stay dependency-safe:

1. **Domain** — Pure business logic (money, aggregates, domain events). No framework or infrastructure imports.
2. **Application** — Commands, queries, and handlers orchestrating use cases (to be added as services grow).
3. **API** — HTTP boundaries (for example FastAPI) translating requests and responses.
4. **Infrastructure** — Databases, message buses, external integrations, and deployment concerns.

Data flows **inward**: outer layers depend on inner abstractions, not the reverse.

## Quick start

### Prerequisites

- Python 3.11+ (see `.python-version` for the pinned patch)
- [Docker](https://docs.docker.com/get-docker/) and Docker Compose (optional; used by `make dev`)

### Install and test

```bash
git clone <repository-url>
cd financial-operations-platform

make setup
source .venv/bin/activate
make install-hooks
make test
```

`make setup` creates `.venv` with Python 3.11, upgrades `pip`, installs Poetry, and runs `poetry install`. Ensure `python3.11` is on your `PATH`.

### Local dependencies (Postgres, Redis, Adminer)

```bash
make dev      # docker compose up -d (see docker-compose.yml)
make dev-down # tear down containers
```

Services (after `make dev`):

- Postgres: `localhost:5432` (user/database `finops` / `finops_db` — see `docker-compose.yml`)
- Redis: `localhost:6379`
- Adminer: [http://localhost:8080](http://localhost:8080)

The Makefile also references an API at `http://localhost:8000` once an API service is added; it is not started by the current compose file alone.

## Project structure

```text
libs/
  domain/           # Core domain: Money, events, Invoice aggregate
    tests/

services/           # Service implementations (per bounded context)
api/                # HTTP API
infra/              # Terraform, Kubernetes, monitoring, etc.
scripts/            # Automation and tooling
docs/               # Architecture notes and guides
.github/workflows/ # CI definitions
```

## Testing

| Command          | Description                                      |
|-----------------|--------------------------------------------------|
| `make test`     | Full test suite (`pytest`)                       |
| `make test-unit`| Tests marked `unit`                              |
| `make test-watch` | Watch mode (`ptw`)                            |
| `make test-cov` | Coverage report under `htmlcov/`               |

## Code quality

| Command        | Description                          |
|----------------|--------------------------------------|
| `make lint`    | `flake8`, `black --check`, `isort --check-only` |
| `make format`  | `black` and `isort` on `libs`, `services`, `api` |
| `make type-check` | `mypy` on `libs/domain`           |

## Documentation

- Use `docs/` for architecture decisions, domain language, and runbooks.
- Keep the domain model and public API contracts documented alongside code changes.

## License

MIT
