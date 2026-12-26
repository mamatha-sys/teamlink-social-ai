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
- The app runs on Vasu's computer until the project is complete, then moves to a server
  (26 Dec 2026). This replaces hosting from M5. DigitalOcean Bangalore is still the choice then.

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

- Encryption of platform tokens is not written, because no tokens exist yet (M5).
- The per-address sign-in limit counts everyone as one address, because the API sees only the web
  server. The per-email limit works. Fix before going online (M5).
- There is no "forgot password" page and no way to add team members in the app yet.
- There is no automatic backup of the database on your computer.

## M1: Brand kit, campaign wizard, strategy and calendar

**The database says what comes next; Temporal does it.** The workflow receives only "something
changed", then reads the campaign's status. A crash, restart or repeated click therefore cannot skip
a person's decision or repeat finished work.

**Spending caps are checked before each paid call.** The most a call can cost is reserved first, and
the database refuses the call if that could pass the campaign cap or the monthly cap. Calls running
at the same moment are counted together. If a connection breaks and the real cost is unknown, the
full reserved amount is counted, so the app's total can be higher than the provider's bill, not lower.

**One dollar is counted as ₹95.** The market rate on 24 Dec 2026 was about ₹92.9. The higher figure
makes the caps act early. Taxes on the provider's bill are not included.

**Code decides dates, platforms and risk. The model writes only words.** YouTube gets videos only. If
code or the model finds a health, finance, legal or political topic, the campaign becomes sensitive,
and a person cannot change that back in the form.

**A model's answer is checked by code.** After three rejected answers a stronger model gets one try.
Then a person is told. A refusal is never sent again in other words.

**Models:** Claude Sonnet 5.6, with Claude Opus 5.6 for the last try. The plan names the 5.5 models;
the newer ones have the same price. Both names are settings.

**Approving a plan does not approve its posts.** Each post still needs its own approval.

### Where the tables differ from Section 15

| Difference | Reason |
|---|---|
| Added `campaign_plans` | Keeps every version of the strategy and who decided on it |
| `content_items` points to an idea, not to a calendar row | One video can go to three platforms, which is three calendar rows |
| Campaign statuses renamed: "reading brief", "check brief", "planning", "check plan" | "Researching" belongs to agents A02 and A03, which are not in the MVP |
| No `embedding` on ideas yet | Repeated topics are compared as text. Similar ones are not detected |

### Known limits

- The Claude connection was tested only against a pretend server, because there is no key yet. The
  quality of real Telugu plans is unknown until then.
- The brand logo cannot be uploaded until file storage arrives in M3.
- Production cost estimates come from Section 19 of the plan. M3 and M4 will replace them with
  measured costs.
- Caps can be lowered per campaign on screen. Raising the ₹3,000 and ₹10,000 limits has no screen yet
  (M6).
- Publishing to Instagram and Facebook needs a public link to the image or video. While the app runs
  on Vasu's computer, the file storage must provide that link (M3 and M5).

## Running without Docker (26 Dec 2026)

Vasu asked to run the app without Docker Desktop. `start.bat` now runs every part directly in
Windows. It downloads fixed versions with checksums into `.local` and installs nothing in Windows
itself. `docker-compose.yml` stays for the server and for automatic checks.

**Garnet replaces Redis on this computer** (Vasu's choice). Redis has no official Windows version.
Garnet is Microsoft's free server that understands the same commands, so the code is the same. The
server will use Redis.

**pgvector is optional.** There is no ready-made build of it for PostgreSQL 18 on Windows. No table
uses it yet. When topic comparison is built, this has to be solved first.

The programs do not start by themselves after a restart of the computer. Scheduled posts (M5) will
go out only while the computer is on and the app is running.

## M2: Scripts, captions, checks and approval (26 Dec 2026)

**What a person approves in M2 is the words.** The picture or video does not exist yet. The database
marks this approval as "words", and refuses to publish with it. When M3 and M4 add the media, the
content changes, so the finished post needs a new approval.

**Every version of the words is kept and never changed.** An edit or a rewrite is a new version. It
cancels an earlier approval, also when only the voice-over or the text on a picture changed.

**One call writes, one call checks.** Writing (A05) and search titles, tags and hashtags (A09) are one
Claude call. Brand (A14), policy (A16) and quality (A17) are one Gemini call. Platform limits (A10) and
the policy word lists are code and cost nothing. Separate calls would cost more for the same text.

**Code decides, not the reviewing model.** The model gives points and exact quotes. Code adds the points
and applies this order:

1. A policy finding always goes to a person. It is never rewritten automatically.
2. A statement without proof sends the post back to the writer.
3. 85 or more passes. 60 to 84 goes back to the writer, at most twice. Below 60 goes to a person.

**Proof is checked by code.** The writer must quote the words in the brief or brand kit that prove a
statement. If those words are not there, the statement is red. A person must confirm every red point,
one by one, before Approve works. The database refuses the approval too.

**The policy word lists are deliberately broad** ("best", "100%", "discount" in health care). A harmless
match costs one click. The lists are in `backend/app/posts/policy.py`. They are not legal advice.

**A person's own words are checked but never rewritten by AI.**

**Sensitive posts need a second person** if the approver started the campaign or wrote a version. If
the organisation has only one person who can approve, that person may, and the audit log records it.

**Phone numbers and web addresses in a post must match the brand kit exactly.**

### Checked in official sources

| Topic | Result |
|---|---|
| Gemini model | `gemini-3.8-flash` instead of the plan's 3.5 Flash. $0.75 / $3.75 per million tokens until 31 Dec 2026, then $1.50 / $7.50. The app counts the 2027 price from the start |
| Gemini API | `generateContent`, which Google still supports. The newer Interactions API stores requests by default |
| Gemini answer length | Users report answers above the requested limit, so twice the limit is reserved from the budget |
| YouTube | Title 100 characters, description 5,000, tags 500 in total, no < or > |
| Instagram | Caption 2,200 characters. Meta's API page still says 30 hashtags, but Instagram allows 5 since December 2025, so the app uses 5 on every platform |

### Where the tables differ from Section 15

| Difference | Reason |
|---|---|
| `scripts` holds the captions too, and is unique per post and version | A post has one language, and its words are written together |
| `qc_reports` and `content_flags` added | The plan's Section 21 asks for the report. Flags record who confirmed each red point |
| Hashtags stay inside the script; no `hashtags` tables | Nothing in the MVP searches by hashtag |
| `content_variants` can exist without a social account | Accounts are connected in M5. Publishing still requires one |
| Platform limits are code, no `platform_capabilities` table | Three platforms with fixed limits |

### Known limits

- Claude and Gemini were tested only against pretend servers. The quality of real Telugu text and of
  the checks is unknown until keys exist.
- The length of the voice-over is estimated from the number of letters. M4 will measure it.
- A new flag confirmed in one version stays confirmed in the next only if the words are identical.
- There are no email or phone notifications. The number beside "Approvals" shows what is waiting, and
  is updated when a page is opened.
