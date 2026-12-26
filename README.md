# Teamlink Social AI

Plans, writes, checks and publishes social media posts in Telugu and English. A person
approves every post before it goes out. Only official platform APIs are used.

- Run it on your computer: [docs/SETUP.md](docs/SETUP.md)
- Why it is built this way: [docs/DECISIONS.md](docs/DECISIONS.md)
- What it will become: [docs/product-plan.md](docs/product-plan.md)

Status: the MVP (milestones 0 to 6) is built. Every AI service and platform is a mock until its key
is added, and none has been used with a real key yet.

| Folder | What it holds |
|---|---|
| `backend/app` | API (FastAPI), workflow worker (Temporal) and the publisher |
| `backend/migrations` | Database tables and the rules the database enforces |
| `backend/tests` | Tests; they need PostgreSQL 18 on port 55432 and Redis on 56379 |
| `renderer` | Draws pictures and videos (Remotion) |
| `frontend/src` | Web app (Next.js) |
