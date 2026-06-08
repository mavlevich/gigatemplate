# Autobahn

Fullstack starter template with FastAPI, React/TypeScript, PostgreSQL, JWT auth, and Docker Compose.

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI + uv + pydantic-settings |
| Frontend | React + TypeScript + Vite + Tailwind CSS |
| Database | PostgreSQL + SQLModel + Alembic |
| Auth | JWT (access + refresh tokens) |
| DevOps | Docker Compose + Makefile |
| DX | devcontainer + pre-commit hooks |

## Quickstart

```bash
git clone https://github.com/YOUR_USERNAME/autobahn
cd autobahn
make dev
```

## Status

Work in progress, not ready for use yet.

## Roadmap

- [ ] v0.1 - project skeleton, docker-compose, Makefile
- [ ] v0.2 - backend: FastAPI + uv + pydantic-settings + health check
- [ ] v0.3 - frontend: Vite + React + TypeScript + Tailwind
- [ ] v0.4 - database: PostgreSQL + SQLModel + Alembic
- [ ] v0.5 - auth: JWT end-to-end
- [ ] v1.0 - devcontainer + init.sh + public release

## License

MIT © [Evgenij Mavlevich](https://github.com/mavlevich)
