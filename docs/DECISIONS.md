# Decisions

Newest milestone last. "Plan" means docs/product-plan.md.

## Product decisions by Vasu (24 Dec 2026)

- One milestone at a time, M0 to M6. Work stopped for Vasu's check after each one
  until M2. On 26 Dec Vasu asked to build M3 to M6 without stopping.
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

## M3 and M4: Pictures, carousels, voice and video (26 Dec 2026)

**A post is approved twice.** First the words, because they are cheap to change. Then the finished
post, with its pictures or video. Only the second approval allows publishing.

**Words are never drawn by an AI picture.** FLUX makes the background only. Our own templates draw the
text with Noto Sans Telugu, which is part of the app.

**Remotion runs as its own small service.** The Python worker asks it over HTTP. It has no keys, no
database access and keeps nothing. It listens only inside the app. Remotion brings its own FFmpeg, so
no separate one is installed.

**Remotion's licence.** It is free for companies of up to three people. A larger company pays $0.01
for each render, at least $100 a month. This depends on Vasu's answer about the team size.

**A paid picture or recording is bought once.** If a later step fails, the retry uses what was already
bought. "Make new pictures or voice" pays again, and says so.

**Every file is checked by code** before a person sees it: size, shape, length, sound level and
empty frames. A file that fails is not shown for approval.

**Mock pictures and voices can never go to a real account.** The publisher refuses
them.

| Provider | Price counted |
|---|---|
| FLUX.2 [pro] (pictures) | $0.03 for the first megapixel, which is all a background needs |
| Sarvam Bulbul v3 (voice) | ₹3 for 1,000 letters, plus 18% GST |
| Pexels (stock clips) | Free, also for commercial use. The maker's name is kept |

**Files are kept on this computer, or in a private Cloudflare R2 bucket.** Instagram fetches the file
from an address, so it needs R2. The address works for a limited time only.

## M5: Accounts, schedule and publishing (26 Dec 2026)

**The publisher is a separate program with its own database login.** Only that login may mark a post
as sending or published. A database rule checks this, so a mistake in the web app or the workflow
cannot publish. The web app also cannot read the stored tokens.

**It refuses without an approval of that exact version.** It checks again just before sending: the
approval, the stop buttons, the account, and that a person agreed to the first post on the account.

**The schedule is read from the database every 10 seconds,** not from Temporal timers. A person can
then move or stop a post at any moment, and the publisher needs nothing else to be running.

**Never twice.** If the answer to a send is lost, the app cannot know whether the post is out. It then
stops and asks a person to look at the account. It does not try again by itself.

**A post that is more than 3 hours late asks for a new time.** This happens when the computer was off.

**Tokens are encrypted with AES-256-GCM.** Each has its own key, locked with `TOKEN_KEY` from `.env`.
Disconnecting an account deletes its tokens.

**Manual steps.** The app shows these because no API does them:

| Step | Reason |
|---|---|
| Facebook AI label on pictures | Meta documents the label only for Reels. Reels get it automatically |
| Make a YouTube video public | YouTube keeps uploads private until Google has audited the app |

The AI label on YouTube and Instagram, and on Facebook Reels, is set through the API.

**Meta's Graph API version is a setting** (`META_GRAPH_VERSION`, now v26.0), because Meta retires
versions.

## M6: Costs, results and attention (26 Dec 2026)

**The owner can change both limits on the Costs page.** The database enforces them.

**Results are collected** a minute after publishing, then every hour for two days, then daily for a month, then weekly. A number that a
platform does not give is shown as a dash, not as zero.

**YouTube results use plain views.** Engaged views need one more permission from the user. It can be
added later.

**Deleting YouTube data.** When a YouTube account is disconnected, its results are deleted, as
YouTube's rules ask.

### Known limits of M3 to M6

- No real FLUX, Sarvam, Pexels, R2, YouTube, Instagram or Facebook account has been used. All were
  tested against pretend servers.
- Scheduled posts go out only while the computer is on and the app is running.
- A one-minute video can take 10 minutes or more on a laptop.
- While the Google app is in test mode, Google ends the access after 7 days, and the account must be
  connected again.
- Docker images were changed but not built, because this development machine cannot run Docker.
- Client accounts, team invitations and email notifications are outside the MVP.

## The interface by modules (26 Dec 2026)

Vasu asked for a professional application with modules and everything inside it. This was read as a
new interface for the features that already exist. No feature of a later phase was added.

- One menu on the left, in the order of the work: Dashboard, Create (Campaigns, Content, Calendar),
  Publish (Approvals, Schedule, Accounts), Measure (Results, Costs), Set up (Brands, Connections,
  My account). On a phone it opens from the Menu button.
- Content and Calendar are new pages over the same data. The calendar shows the planned day of a
  post, or its real time once one is chosen. It does not move posts; the time is changed on the post.
- A post is shown as it will look on each platform. That is our drawing, not the platform's own.
- MOCK is one line on every page, with a link to Connections, and a label wherever a sample is shown.
- The addresses of the old pages did not change, because an update is extracted over the old folder.
  A page that is moved would stay behind in the old place.

## Keys typed into the app (28 Dec 2026)

Vasu asked for fields in the app to connect the real accounts.

- The Connections page saves service keys in the table `service_connections`, encrypted with
  `TOKEN_KEY`. They are laid over the environment variables; `.env` still works and nothing secret
  is in the code or in git. The api, worker and publisher read them again every 3 seconds.
- The keys belong to the installation, so only the owner of the first organisation may see the last
  four characters or change them. Every change is in the audit log without the value.
- Claude, Gemini, FLUX, Pexels and R2 are asked whether they accept the key before it is saved.
  Sarvam has no free request for that; Google and Meta are checked when an account is connected.
  None of these checks has been tried with a real key.
- Social media passwords are still never asked for. Accounts are connected on the platform's page.
- With R2 on, a file that was made earlier is read from this computer, and sent to the bucket the
  first time a platform needs its address.

## App screens in English only (30 Dec 2026)

Vasu chose it for the screens. The languages of posts, pictures and videos are unchanged, so Telugu
content still shows in Telugu.
