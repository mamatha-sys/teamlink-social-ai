# Decisions

Newest milestone last. "Plan" means docs/product-plan.md.

## Product decisions by Vasu (24 Dec 2026)

- One milestone at a time, M0 to M6. Work stops for Vasu's check after each one.
- Teamlink's own accounts first. No client accounts in the MVP.
- No AI avatar, AI-generated video or music. Videos use stock clips, AI images, a Telugu or
  English voice and animated text.
- Cost caps: ₹3,000 per campaign and ₹10,000 per month.
- Claude writes and Gemini reviews. The pass score is 85.
- Claims without a source are shown in red. Each one must be confirmed before Approve works.
- Notifications appear inside the app only.
- Hosting is DigitalOcean Bangalore, from M5.

Still open: legal company name and domain; who signs in and who checks the Telugu; the first
brand and its logo and colours.

## M0: Foundation

**The database enforces the approval rule, not only the code.** A publishing job cannot be
scheduled or sent unless a named person approved that exact version of the post. Changing the
post cancels the approval. A mistake in later code therefore cannot publish something unapproved.

**Tenant isolation is on for every table that holds an organisation's data.** The app signs in to
the database with a role that cannot switch it off. The one exception is `user_sessions`, which is
read before the organisation is known. It holds only hashes of session tokens.

**The audit log and the cost ledger can only be added to.** Audit rows are linked by hashes, so a
changed row can be detected. A database administrator could still switch this protection off.

**Sign-in.** Passwords are stored as argon2id hashes. Access lasts 15 minutes and renews itself for
up to 14 days. Using an old renewal token again ends the session. Five failed or successful tries
per email in 15 minutes is the limit.

**Mocks are never silent.** Every mock result is marked as a mock, and the app shows a yellow banner
while any mock is in use. A misspelt adapter name stops the app from starting.

### Where the tables differ from Sections 14 and 15 of the plan

| Difference | Reason |
|---|---|
| Added `user_sessions` | Needed to sign a person out on the server |
| Added `content_hash` to posts and approvals | Ties an approval to exact content |
| Added a "paused" control per organisation and per account, besides the global one | The kill switch must work at each level |
| An approval must name one post version | Otherwise it is unclear what was approved |
| "Auto-approved" is refused by the database | The MVP always needs a person |
| Analytics numbers may be empty | "The platform did not say" is different from zero |
| Links between tables include the organisation | A row cannot point at another organisation's row |
| Tables for later phases are left out: experiments, competitors, keywords, voice consents, workflow builder, agent configurations | Outside Section 20 |
| Tables used by a later milestone arrive with it: ideas, calendar, scripts, hashtags, daily account metrics, notifications, API usage | They are easier to get right when first used |

### Technical choices

- PostgreSQL 18, Redis 8, Temporal, Python 3.13, Node 22, Next.js 16.
- Temporal runs as its single-file development server on your computer. Production needs a different
  setup, decided in M5.
- File storage starts in M3, with Cloudflare R2. MinIO no longer publishes a Docker Hub image, so a
  local replacement is chosen then.
- TypeScript stays at 6.0 because the Next.js lint rules do not support version 7 yet.

### Known limits, to be handled later

- Cost caps are stored but not enforced yet (M1).
- Encryption of platform tokens is not written, because no tokens exist yet (M5).
- The per-address sign-in limit counts everyone as one address, because the API sees only the web
  server. The per-email limit works. Fix before going online (M5).
- There is no "forgot password" page and no way to add team members in the app yet.
- There is no automatic backup of the database on your computer.
