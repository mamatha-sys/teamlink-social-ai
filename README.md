# Teamlink Social AI

Plans, writes, checks and publishes social media posts in Telugu and English. A person
approves every post before it goes out. Only official platform APIs are used.

- Run it on your computer: [docs/SETUP.md](docs/SETUP.md)
- Why it is built this way: [docs/DECISIONS.md](docs/DECISIONS.md)
- What it will become: [docs/product-plan.md](docs/product-plan.md)

Status: Milestone 0 (foundation). Every AI service and platform is a mock.

| Folder | What it holds |
|---|---|
| `backend/app` | API (FastAPI) and workflow worker (Temporal) |
| `backend/migrations` | Database tables and the rules the database enforces |
| `backend/tests` | Tests; they need PostgreSQL 18 on port 55432 and Redis on 56379 |
| `frontend/src` | Web app (Next.js) |
