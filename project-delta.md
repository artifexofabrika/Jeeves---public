# Project Delta — Jeeves

Tracks the distance between where the project is and where "Ready to Launch" sits, with milestones
marked met and unmet, plus a dated log so a successive instance does not have to reconstruct the
thread from git history.

**Relationships.** `PHILOSOPHY.md` states what Jeeves is and the invariants it must satisfy.
`PROJECT-STATE.md` is the audit of record — the evidence base produced by the read-only evaluation of
2026-11-23; this file references it and does not restate its findings. `PARKING-LOT.md` holds work
that is real but not now.

**Status vocabulary.** MET · ACTIVE · UNMET · BLOCKED (needs a fact or decision) · DEFERRED (decided
later, deliberately) · OUT OF SCOPE. The evidence column must point at a file, a command result or an
audit section. An opinion is not evidence.

**Cadence.** Updated at least once per session, and immediately on any major milestone or change of
direction. Newest session first in the log.

**How status is reported.** When the owner asks where things stand, answer in three parts, in this
order: **Current state** (where we are against the roadmap), **Future state** (the roadmap itself),
**Parking lot** (things raised but deliberately not being done). This is how he works; do not make
him ask three times.

---

## Current state — 2026-11-23

**Hardware.** Jetson Orin Nano 8GB "Super" Developer Kit — 8 GB 128-bit LPDDR5 at 102 GB/s, usable
≈ 7.4 GB. Storage is a 256 GB NVMe SSD; the SD card that failed has been removed from service. A
2 TB option exists. Production units are specified at 1 TB minimum.

**Software.** Branch `main`. 25 Python modules at root plus `modules/` with seven module packages.
No automated tests; verification is `compileall` plus curl against the running service. Runs as
`jeeves-web.service` on port 8443 with mkcert TLS.

**Runs.** Modular Flask app (`modules/`: lake, wellness, memory, settings, plus crypto/stocks/email
stubs), chat UI with persistent transcript, local Piper speech out (`/tts`) and local Whisper speech
in (`/stt`), Qwen2.5-3B on 8080 for generation, ChromaDB lake with hybrid retrieval and authority
weighting, health page with weight trend and editable standing rules, hashed single-user auth with
lockout and CSRF checks.

**Does not run.** Crypto and stock trading (deleted with `dashboard_module.py`; rebuilding under
M7). Email (module is a stub; a working IMAP implementation sits unused in `email_skill.py`).
Wearable import. Anything requiring a cloud service.

**Memory.** Measured 2026-11-29: `jeeves_web.py` at 73.9 MB idle, 508 MB after the first
lake-aware request loads `sentence-transformers`. Piper adds ~200 MB per synthesis process,
`faster-whisper` holds ~500 MB once loaded.

**Memory.** Measured on the target board 2026-11-29 with `llama-server` (Qwen2.5-3B, 3.48 GB)
resident: `jeeves_web.py` sits at **73.9 MB idle**, rising to **508 MB** after the first
lake-aware request loads `sentence-transformers`/PyTorch. Board had 2339 MB available before the
start and 1980 MB after, with `free` down to 86 MB — the estimates in `PROJECT-STATE.md` §2 hold.

Evidence for all of the above: `PROJECT-STATE.md` §1–§3.

## Future state — "Ready to Launch"

A unit that can be handed to its owner: one model tier running within its memory budget, TLS trusted
by a phone, an authenticated interface reachable only over a private tunnel, health and financial
data encrypted at rest with a rotation backup proven to restore, a single crypto execution path with
real caps and a human approval step, an install that works from a clean JetPack image with
`requirements.txt`, and a valet that says "I do not know" instead of guessing.

Launch is not: 14B, fine-tuned persona layers, multi-user, any cloud dependency, or a second model
server running alongside the first.

**The 3B is the ceiling, by decision.** The owner's ruling, 2026-11-30: the 3B cannot be completely
tuned into the valet that is wanted, and the remaining distance is not to be closed by adding more
guard text, more keyword routing or more prompt scaffolding — that is how the persona became
restrictive in the first place, and every rule added costs prompt tokens and therefore seconds.
What is achievable on 3B has been done: records grounded and refused when unsupported, live facts
refused or searched, voice in and out local, a backup that restores. The rest waits for a 7B or 14B
on the NX 16 GB or an AGX — a commercial decision (M10), not a task. Measured for the change: a 7B
Q4 needs about 6 GB against 2.4 GB free on this board today, so it is not a tuning change but a
different machine; generation would also fall from 17 tokens a second to about 9.


## Milestones

| ID | Milestone | Status | Evidence / next action |
|---|---|---|---|
| M0 | Read-only audit of record | **MET** | `PROJECT-STATE.md`, 2026-11-23 |
| M1 | Documentation protocol in place | **MET** | This file set |
| M2 | Boots cleanly on the target board | **MET** | `compileall` clean on all 31 modules; entry point serves **HTTP 200 on https://192.168.100.2:8443**; TLS guard exits 1 naming missing files; RSS measured 73.9 MB → 508 MB. Required one fix: an `IndentationError` at `jeeves_web.py:545` inherited from `98aeb4b` |
| M3 | TLS trusted by phone and tablet | **ACTIVE** | Unblocked 2026-12-02: the mkcert root CA is served at `/rootca.pem` (certificate only, no login needed) so each phone installs it by URL rather than by cable. Cert SANs already cover `192.168.100.2`, `koorsus` and `localhost`. Remaining: he installs it on the Android and Apple phones — iOS needs the second step, full trust under Certificate Trust Settings — and then the PWA installs to the home screen |
| M4 | Auth, CSRF and interface binding | UNMET | Session auth, CSRF tokens on all POSTs, bind to the tunnel interface rather than `0.0.0.0` |
| M5 | Backup that restores | **ACTIVE** | Installed and proven 2026-11-30 19:00, `jeeves-backup.service` with a 03:45 timer: snapshot quiesced the service inside one second, staged three artifacts, counted the lake at 130 records, wrote a 686 KB archive, and the verification decrypted it, checked the stream, and queried both collections. First defect found by the install: the status file went to `/root/.jeeves` because a root oneshot has root's `HOME`, so the alert channel was dead while the journal looked clean — fixed, with two `selftest` checks so it cannot return. `selftest` passes in 5.5 s and proves a damaged archive and a truncated one are both refused. **Escrow drill performed 19:31**: the passphrase in the owner's vault, typed at a prompt rather than read from the key file, decrypted `jeeves-20261130-190421.tar.gz.enc` and listed archive members — `state/.jeeves/` first, with the listing truncated by `head` before the lake. Decryption succeeding is what the drill proves; the contents had already been proved by the 19:04 verification. So the off-device copy is the key that opens the archives, not a note claiming to be. Remaining: the off-device rotation itself, which waits on the annex board (PL-46) |
| M6 | PWA replaces Telegram | **DEFERRED** | Dropped for the first launch (2026-11-29). Telegram stays retired on privacy grounds; how remote access works is an open question, not a milestone |
| M7 | One crypto execution path with real limits | UNMET | Choose paper-sim or broker+adapters, delete the others; enforce caps in the execution path; approval gate |
| M8 | Shipping model tier | UNMET | 3B–4B within 8 GB; embedding model cached at module scope; summariser attached to a model server that actually runs |
| M9 | Installable by someone else | UNMET | `requirements.txt`, install doc, first tests |
| M10 | NX 16GB and 7B validation | DEFERRED | Commercial decision; arithmetic in audit §2 |
| M11 | 14B on AGX 32GB | OUT OF SCOPE | Launch does not require it |
| M12 | VPN substrate decision | **BLOCKED** | Needs one fact: does the ISP provide a public IPv4, or is it CGNAT? |
| M13 | Systemd units match the board and are installed | **MET** | `jeeves-web.service` rewritten for `User=jeeves`, `WorkingDirectory=/home/jeeves/jeeves`, venv interpreter, `EnvironmentFile=-/home/jeeves/.env`. Installed at 16:53, `enabled`, and verified by `kill -9` on the main PID: systemd restarted it (109899 → 109943), state `active` |
| M14 | Modular tree with identity settings | **ACTIVE** | `modules/` loader plus `settings`, `wellness` and `lake` modules live; greeting returns pleasantry + module brief; `/call me`, `/your name`, `/brief` work; identity in `~/.jeeves/settings.json`. Remaining: move wellness handlers, then `datalake/` internals |
| M15 | Data lake module with honest inventory and ingest | **MET** | `/lake` page lists collection counts and real sources with a paste-ingest form; "what is in the data lake" answers from Chroma (68 records, sources named); internet-search questions answer from `WEB_SEARCH_ENABLED` |
| M16 | Web search restored and labelled | **MET** | `ddgs` 9.16.1 installed; `WEB_SEARCH_ENABLED=true` in `~/.env`; explicit trigger (`/search …`, `search …`, `look up …`) returns real DuckDuckGo results prefixed "From the web, not your records". No key required; Brave remains optional |
| M17 | ARKIV-grade ingestion and hybrid retrieval | **MET** | `modules/lake/chunking.py` is the token-based, heading-aware splitter ported from ARKIV; `modules/lake/retrieve.py` fuses semantic and keyword rankings (RRF). `query_lake` keeps its signature and returns hybrid results. Verified end to end: two chunks ingested from a bloodwork memo, then asked "what was my fasting glucose" → 104 mg/dL on 2026-03-14 |
| M18 | Lake accepts file uploads | **MET** | `/lake` form takes `.txt .md .markdown .csv .pdf .docx` via `modules/lake/extract.py`; `pypdf 6.21.1` and `python-docx` installed in the venv. Verified with a `.md` upload (heart rate 58 bpm retrieved) and a generated `.docx` (Metformin and penicillin allergy both retrieved). Chat retrieval widened from 1 chunk to 3, which was silently truncating two-part answers |
| M19 | Wellness capture from ordinary conversation | **MET** | `capture(text, reply)` in `modules/wellness`, called by the core after each reply on a background thread with a narrow signal list (body, mood, food, medication, sleep). Skips explicit `add to wellness` messages to avoid duplicates. Verified: "hell of a day, back aching, exhausted from work stress" became a wellness entry, and the greeting reports it |
| M20 | Real health corpus ingested and answering | **MET** | `health-data-export.md` (26 chunks) and `handoff-health-check.md` (19 chunks) ingested as separate sources. Verified answers: weight average ~243.5 lb, protein 110–135 g/day aim 125, walking HR ceiling 115, full supplement/medication list. Chunker now preserves newlines so tables survive. Chat retrieval set to **2 chunks**: measured, three made the 3B deny holding a figure it had been shown |
| M21 | Standing interaction rules, always in context | **MET** | Rules live in `~/.jeeves/health-rules.md` (mode 600, outside the repo, editable without a code change) and are injected on every turn by `Wellness.standing_context()`. Verified: "should I add more fiber" → refuses and gives the reason; "I am feeling pretty low today" → acknowledgement, no safety check, no advice. Emotional statements now bypass retrieval entirely, because the record-answering prompt turned "I feel low" into "let's check your intake records" |
| M22 | Sidebar generated from loaded modules | **MET** | Modules declare `order` and `path`; the rail is built from the loader, so a module appears when it loads and vanishes when it fails. `/modules` returns the live list as JSON. Currently: Chat, Data Lake (10), Health (20), Settings (90) |
| M23 | Health page | **MET** | `/health` shows entry counts and the newest 40 entries, a quick-log form, and an editor for `~/.jeeves/health-rules.md` that writes immediately with mode 600. Verified: log entry appears with timestamp and count moves; rules round-trip saves intact (1460 bytes, 8 bullets) |
| M24 | Single-user hardened authentication | **MET** | scrypt verifier in `~/.jeeves/auth.json` (n=16384, 32-byte salt, mode 600), password never stored. Session cookie `Secure; HttpOnly; SameSite=Lax`, 12-hour life, signed by a rotating key. Lockout after 5 failures for 15 minutes per address. Cross-origin POSTs rejected with 403. Verified: correct password 302, six wrong attempts lock on the sixth, evil-origin POST refused |
| M25 | Weight trend on the Health page | **MET** | Parses dated rows from the ingested tables and draws an inline SVG (no library, no network). Rows are sorted by parsed date because Chroma returns chunks in no guaranteed order — trusting arrival order gave the wrong "latest". Verified: 244.6 lb latest, −9.4 lb across 12 readings, matching the document (254 peak → 244.6 on 16 Nov) |
| M26 | Icon navigation with honest stub modules | **MET** | Modules declare `icon`; the rail renders icon and label from the loader. Rail now: Chat 💬, Data Lake 🌊, Health 💚, Crypto ₿, Stocks 📈, Email ✉, Settings ⚙. Crypto, Stocks and Email are real modules whose pages state what is not built and why; none declares a capability, so the model cannot claim them. Verified all six pages return 200. `self_name` now also drives the page placeholder and the opening line, so the assistant name is a single variable everywhere |
| M27 | Local speech synthesis (Piper, British) | **MET** | `piper-tts` installed in the venv with `en_GB-alan-medium` (61 MB) at `~/.jeeves/voices/`. `/tts?text=` synthesises on the board and returns WAV; the page plays it and keeps the browser voice only as a fallback. Verified: 203 KB WAV for a two-sentence reply. Nothing about the audio leaves the machine |
| M28 | Local speech input (faster-whisper) | **MET** | `/stt` transcribes uploaded audio with `faster-whisper small.en` at int8 on six threads, model loaded lazily. The chat bar has a microphone button; the transcript lands in the input box for review before sending. Verified: 4.4 s of speech in 4.3 s, exact text |
| M29 | Conversation memory that survives the turn | **MET** | `modules/memory` keeps the last 8 things he said, verbatim, and injects them into every prompt via `standing_context`, which the core now *composes* across modules rather than taking the first. Verified: "where is my brother visiting from" → Denver, and the garage remark recalled, neither of which exists in the lake |
| M30 | Post-generation grounding check | **MET** | Every figure in a record-based reply is compared against the supplied context; an unsupported number triggers one repair pass and, failing that, the reply is replaced with an honest refusal. Unit-tested: supported figures pass, an invented 172 is caught, dates from the records are allowed. Verified live: protein, weight and heart-rate answers all pass |
| M31 | Transcript survives reload; persistent nav | **MET** | Every exchange is appended to `~/.jeeves/transcript.jsonl` (mode 600) by an `after_request` hook, trimmed at 2 MB, and restored on load via `/history`. The core injects a fixed nav bar into every HTML page except the chat, so no page depends on the browser back button |

### M2 — boot and measurement checklist

Run on the target board, as the user the unit runs as. Record the results in the session log below;
this is the first milestone whose evidence is a measurement rather than a reading.

1. Port free? `ss -ltnp | grep 8443` — if something is there, pick another and set `JEEVES_WEB_PORT`.
2. Certificates: mkcert cert and key at `~/ssl/cert.pem` and `~/ssl/key.pem`, or set
   `JEEVES_TLS_ENABLED=false` for a first plain-HTTP test. With TLS on and files missing the app now
   prints which paths it wanted and exits 1 rather than starting half-broken.
3. Lake path: `LAKE_INDEX_PATH` should point at the NVMe, not the old SD mount. `mkdir -p` it first.
4. `systemctl start llama-server`, confirm 8080 answers.
5. `python3 jeeves_web.py` — expect one startup line naming scheme, host and port.
6. Measure with both processes resident: `free -m`, and RSS per process
   (`ps -o rss=,cmd= -p $(pgrep -f jeeves_web)`) plus `systemctl status llama-server`.
7. Measure the peak: RSS before and after one lake query from the dashboard, so the embedding-model
   cost is a number rather than an inference.

## Conventions

**Python filenames.** `jeeves_<domain>_<role>.py`, lowercase, underscores only — hyphens are illegal
in an importable module name, so `jeeves-app.py` cannot be imported at all. The prefix namespaces a
flat root folder against the standard library and against anything installed. Roles in use: `_web`
and `_chat` for entry points; a bare domain name for a Flask page (`jeeves_dashboard.py`); `_advisor`
for an LLM decision loop; `_paper` and `_broker` for order execution, which is the distinction the old
names hid; `_engine` for shared logic; `_ingest` for pipelines; `_log`, `_search`, `_graph`, `_keys`
for supporting modules.

**Folders.** A folder supplies its own prefix, so `adapters/coinbase.py` needs none.

**Documented exception.** `config.py` keeps its name. The README instructs users to edit it, `.env`
tooling and the `dotenv` convention expect it, and every module imports it; renaming it would touch
every import and the install documentation for no gain.

**Application.** New files conform from the moment they are created. Existing survivors are renamed
the next time they are opened for other work. Files scheduled for deletion are **deleted, never
renamed**: the Telegram bridge, `mirror_service.py`, the duplicate `trading_blueprint.py` and
`trading_routes.py`, `static/trading.js`, `demo.html`, `landing.html`, and the stray 73-byte
`persona.txt`.

**Markdown.** Governing documents in uppercase with hyphens: `PHILOSOPHY.md`, `PROJECT-STATE.md`,
`PROJECT-DELTA.md`, `PARKING-LOT.md`.

**Runtime state.** Never tracked, never named after a module: `~/crypto_sim_portfolio.json`,
`~/trade_history.json`, `~/personal_graph.json`, `~/api_keys.json`, `~/trade_daily_equity.json`.

**Templates.** `.example` suffix for anything a user must copy and fill; no real credential in any
tracked file (audit §4).

## Decisions log

**2026-11-23 — Target board confirmed** as the Orin Nano 8GB Super Developer Kit. Audit §2 rewritten
against 7.4 GB usable; conclusion that today's stack (~2 GB) fits with room.

**2026-11-23 — Storage.** Failed SD card replaced with a 256 GB NVMe SSD. 2 TB upgrade available; not
taken. Production units specified at 1 TB minimum.

**2026-11-23 — Backup standard.** Two USB drives in rotation, LUKS-encrypted. Decided before the card
failure; **not implemented in the repository** — no script, no unit, no `cryptsetup` call exists.

**2026-11-23 — Telegram retired in favour of a PWA over VPN.** Reason: bot traffic and message
history sit on a third party's infrastructure, which contradicts invariant I1 for medical content. It
was a testing channel, not the product.

**2026-11-23 — TLS via internal CA.** mkcert, already the standard on other projects, rather than a
public certificate.

**2026-11-23 — VPN substrate.** Plain WireGuard preferred for one server and two or three client
devices; Headscale researched and documented as the fallback if CGNAT forces a relay. Blocked on the
CGNAT test (M12).

**2026-11-23 — Documentation protocol adopted.** Philosophy, Delta, Parking Lot, with
`PROJECT-STATE.md` retained as the audit of record that the Delta references rather than duplicates.

**2026-11-23 — Grounding contract accepted** as invariant I2, which obliges changes to `/chat` and
forbids trading on unparsed model output.

**2026-11-29 — I1 rescoped to records, not air-gapping.** A search the owner requests necessarily
sends its query outward; what must never leave is his record or a query derived from it without his
asking. The invariant now says so, and the self-knowledge block matches: records stay, requested
searches go, and answers from outside are labelled as such.

**2026-11-29 — Modular architecture adopted.** `ARCHITECTURE.md` defines the module contract:
`id`, `label`, `register`, `capabilities`, `brief`, `handle`. Self-knowledge and the greeting brief
are derived from loaded modules rather than hard-coded, so the model can neither claim a capability
that does not exist nor deny one that does. Core keeps only the app factory, auth, prompt assembly
and the UI shell. Migration is incremental, with the app running at every step.

**2026-11-23 — Naming convention adopted.** `jeeves_<domain>_<role>.py`, underscores, because hyphens
break imports. New files conform immediately; survivors are renamed when next opened; files pending
deletion are not renamed. `config.py` is a documented exception. The two misleading crypto survivors
are settled by name now and applied when M7 lands: `crypto_sim.py` → `jeeves_crypto_paper.py`,
`trading_advisor.py` → `jeeves_stock_advisor.py`.

**2026-11-30 — M5 snapshot method: stop the appliance, do not copy around it.** Chroma keeps
metadata in sqlite and vectors in per-segment files; a copy that catches one ahead of the other
restores to an index that answers wrongly rather than failing, and no count check reliably detects
that. The payload is about 2 MB, so the copy costs a second: `jeeves-web` is stopped, the artifacts
are staged, it is started again, and only then is anything tarred or encrypted. If any step fails
the service is restarted first and the failure reported second, because a backup that leaves the
appliance down is worse than one that did not run. `JEEVES_BACKUP_QUIESCE=none` exists for tests and
for a run by hand with the service already down.

**2026-11-30 — What the archive does not carry.** `~/.env` (three lines, one of them the live
bootstrap password), `~/.jeeves/voices/` (61 MB of Piper model, 1.8 GB across thirty archives, and
re-downloadable), and the repository (git is its own copy; `VERSIONS.txt` in each archive records
the commit). A missing artifact is a WARN and a non-zero exit, never a silent omission.

**2026-11-30 — LUKS retained as the target medium; the test waits for the annex board.** The owner's
ruling, after the argument was made once and answered: LUKS on two rotation drives is the intended
medium, it has never been exercised on this hardware, and it will be proved on the annex board when
that arrives. Until then it is theoretical and parked (PL-46) rather than abandoned. The per-archive
AES-256 that Arkiv, Koorsus and the appliance already run is the working mechanism and Jeeves follows
it, with the key at `/etc/jeeves-backup.key`, mode 600, root, outside the repository and inside no
archive. No further design work on the medium until there is hardware to try it on.

**2026-11-30 — Wearable scope: Pixel Watch and Apple Watch, entered by voice, not byAPI.** The two
devices that matter, and no others. Neither can be pulled directly by this board: Apple Health has no
cloud API (it exports a zip, or a phone shortcut does the work), and Health Connect lives on the Android
device. Since the owner's preferred form is to say what the watch or Strava reported — "my Strava says I
ran five kilometres in 32 minutes" — the work is conversational activity logging: distance, duration,
activity and the day, parsed from ordinary speech. Strava download stays available as an import option.
This removes an OAuth integration, a refresh-token store and a rate limiter from the roadmap.

**2026-11-30 — The phone surface is a PWA, and the VPN comes after it.** Both an Android and an Apple
phone, over the LAN first, once the mkcert root CA is trusted on each. Remote access is a VPN, not a
public port, and its substrate decision still waits on one fact: whether the ISP provides a public IPv4
or CGNAT (M12). PWA before VPN because the PWA is useful inside the house and the VPN is not useful at
all until the tunnel question is answered.

**2026-12-04 — Renaming is deferred and will be done once.** The product name is likely to become
Amanuensis, and the valet's own name is already "Beeker", but nothing is renamed now: repository,
paths, service names and documents keep "Jeeves" until the appliance is finished, and then the change
happens in one pass rather than in the middle of a working system. Practical consequence noted for
later: settle the name before anything goes to a printer, because the wordmark appears on the cards
and on the site.

**2026-12-04 — The product is called Amanuensis. Internal names stay Jeeves.** Owner's decision. The
brand, the site, the cards and anything a customer reads become **Amanuensis**; the repository, the
`~/jeeves` path, `jeeves-web.service`, `/mnt/jeeves-backup` and these documents keep "Jeeves" as the
internal name, which costs nothing and avoids a rename that touches every path for no functional gain.
Two consequences to settle before anything is printed: the name must be spelled **amanuensis** on
every surface (a-m-a-n-u-e-n-s-i-s), since dictation produces variants; and the valet's own name is a
separate question from the brand — it currently answers to Beeker, and may keep doing so.

Domain check, 2026-12-04: `amanuensis.com`, `.io`, `.app`, `.dev` and `.ai` all resolve, so the
single-word domains are taken; `getamanuensis.com` has no A record and may be free. He already owns
`artifexofabrika.com`, which is the cheaper answer — a product page at a path, not a new domain.

## Session log

### 2026-11-30 — Session 5: a backup that can be proved







Started from the case-collision repair at `73f6509`. Checked both directions rather than trusting
the report: `ls -1 *.md` and `git ls-files "*.md"` return the same eight names, and a
case-insensitive duplicate scan over the whole tree returns nothing. The Windows working copy held
the entire document set in lowercase, so any `scp` from it would have re-created the twins; the five
uppercase documents were renamed to the tracked case. Two defects in `HANDOVER.md` were repaired
with the rest: the filename pin had been inserted *inside* the table, splitting it in two, and lines
3–5 still pointed at `PROJECT-DELTA.md` and `PARKING-LOT.md` in uppercase — which is the mechanism
by which the collision recurs. The four files the board has deleted remain on Windows and must stay
out of every scp list.

Found by looking at the board instead of the documents: **Jeeves was the only product on it with no
backup at all.** Arkiv, Koorsus and the appliance each run a nightly job at 03:00, 03:15 and 03:30,
each writing an encrypted archive, verifying the decrypt, checking sqlite integrity and pruning —
sixteen archives deep for the appliance. Nothing named `/mnt/lake/index` or `~/.jeeves`. The Delta's
"two USB drives in rotation, LUKS" has never been implemented anywhere on this machine; what
actually runs is per-archive AES-256 with the key at `/etc/koorsus-backup.key` and a human export to
a USB stick. That disagreement is the owner's to settle, so it is parked as PL-46 rather than
silently chosen.

Built `backup/` on that pattern rather than a fourth variation of it: `jeeves_backup.py`, a manifest,
`jeeves-backup.service`, `jeeves-backup.timer` at 03:45 (after the other three, same disk), and a
README that carries the install window and the restore drill.

Three things were proved rather than asserted. The cycle: `selftest` runs snapshot, verify,
exclusion, restore in a temp dir against a synthetic lake, in 4.4 s. The guards: a bit flipped in an
archive is refused on its gzip CRC, a truncated one on its decrypt padding — the first attempt
caught the damage only by a missing file three steps later, which was luck, so the stream check was
added. The alarm: a status file dated fifty hours back put "the last backup was 50 hours ago." into
the greeting, and a failed run put its reason on the Settings page. The real lake was then archived
and verified (587 KB, 2 collections, 129 records, restored index answering a query). Every test
artefact was removed afterwards; `backup-status.json` is absent again, so the Settings page reads
"the record has never been backed up" until the timer runs.

**Open.** M5 cannot be MET without one root window: generate the key, create `/mnt/jeeves-backup`,
install the two units, and watch the first run. The off-device export waits on the drives, and the
escrow drill waits on the key existing.

**Same day — the window ran, and it found a defect.** The install completed at 19:00:30: the service
was stopped and restarted inside the same second, three artifacts staged, the lake counted at 130
records, a 686 KB archive written, and the verification decrypted it and queried both collections.
Then the check that mattered: `~/.jeeves/backup-status.json` did not exist. The unit runs as root,
so `~` was `/root`, and the status file had been written to `/root/.jeeves` — the snapshot was
recorded where nothing reads it, and the alert channel built an hour earlier was dead while the
journal looked perfect. A root-owned 600 file at the right path would have failed the same way,
since the app runs as jeeves. Both are fixed: the status path now derives from the manifest's
`state` artifact rather than from `HOME`, the file is chowned to the directory it lands in, and a
run whose result cannot be recorded exits non-zero instead of succeeding. `selftest` gained two
checks — that the status file exists, and that the derived path is the manifest's — so the defect
cannot return unnoticed. The failure is in `HANDOVER.md` as a trap, because it is the general shape
of every root oneshot on this board, not a backup peculiarity.

The rerun at 19:04 wrote the status where it belongs: `/home/jeeves/.jeeves/backup-status.json`,
600, owned jeeves, so root writes and the app reads. The Settings page now reports "Last snapshot 2
minutes ago — 686 KB, 130 records, 2 archives kept", and the greeting stays silent while the run is
healthy, which is the intended behaviour rather than a missing check. The key was read off the board
by hand and recorded by the owner; it is not in the repository, not in an archive, and it was not
sent to the assistant, which had no need of it.

At 19:31 the escrow drill was run rather than assumed: the passphrase from the vault, typed at a
silent prompt so it never reached a command line or a history file, decrypted the same archive and
began listing its members (`state/.jeeves/` first; `head` truncated the rest). The vault copy is
therefore the key that opens the archives. The drill's own cleanup failed on the root-owned copy it
had made in `/tmp`, and the plaintext tarball it produced was removed — a reminder that a
verification which writes plaintext to a shared directory has to clean up after itself.

**Voice interaction reworked, 20:05.** The chat page's microphone had required three taps since the
day it was written — start, stop, send — and the state label sat in the header where a stopped
recorder was indistinguishable from a running one. That is now one tap: the recorder watches its own
input level, ends 1.1 s after speech stops, transcribes, and sends the transcript. A second tap still
stops it early, and `AUTOSEND = false` in the block restores fill-then-review if that turns out to be
the better default. The microphone moved from the header into the composer beside Send, because it
belongs where the text goes. Confirmed by the owner at 20:15 as "almost identical to the original way
it was working", which also settles the auto-send question in favour of sending: `AUTOSEND` stays true.

Checked rather than assumed: the served inline script parses (`new Function` in the browser tool,
8220 characters), and `/stt` answers a MediaRecorder-shaped webm as well as a wav — a 4.4 s clip
transcribed exactly — so if the browser flow still misbehaves the fault is in the page, not the
recogniser. There is no JavaScript engine on the board and none on the Windows box, which is why the
syntax check had to go through the browser: worth remembering for the next inline-script change.

**Latency, measured rather than guessed (20:20).** The model never slowed down: generation is a flat
17 tok/s all day (median 17.2, max 18.9), because it is the board's ceiling at this size and quant.
What varies is what happens before generation, and two of those were mine.

- A record question builds a 1488-token prompt: 404 of standing rules and recent statements, 397 of
  self-knowledge, ~120 of persona and guard, ~550 of two retrieved chunks. Prefill at 516 tok/s is
  2.9 s; generation of a 25-40 token answer at 16.5 tok/s is 1.6-2.4 s.
- **Retrieval is 12.3 s cold and 0.07 s warm.** That single number explains the whole complaint: every
  `kill -9` restart today (four of them) reset the embedding model, so the first record question
  afterwards paid twelve seconds on top of the answer.
- **Whisper stayed resident for ever after one dictation**, adding ~0.8 GB to the web process and
  pushing the board into zram swap — 1353 MB of it — which slows everything that follows.

Fixed: the retrieval model is warmed in a background thread at startup, so the twelve seconds fall
before anyone asks anything; the transcription model is released after five minutes idle
(`JEEVES_STT_IDLE_SECONDS`), proved by shortening the window to 45 s and watching "STT: released the
model" with the web process falling from 1.14 GB to 1.02 GB; and the speaker toggle now shows its
state as icon and colour rather than a slight dimming. Steady state afterwards: casual question
0.18 s, record question 5.8-6.7 s, web process 540 MB.

Two things broke and were fixed inside the same hour, both mine. An inline `\u` escape in the page's
JavaScript is read by *Python*, which turned a surrogate pair into a lone surrogate and made `/`
return 500 until it was moved to `String.fromCodePoint`; then the comment explaining it reintroduced
the same fault as a truncated escape. Both are in `HANDOVER.md` as traps, since the page's script
lives inside a Python string and the failure mode is a 500 rather than a visible JavaScript error.

**Spoken replies, 20:12.** Only the first reply was ever audible, and the cause was not the board: `/tts`
answered four consecutive requests with 200 and a valid WAV each time, so Piper is fine. The page built
a **new** `Audio` object for every reply, and a browser refuses to play a fresh element outside a user
gesture — after the first, which rode the tap that started it, every later one was refused silently.
Fixed by keeping one audio element for the life of the page, priming it inside a real gesture
(`primeAudio()` on the microphone and on Send), swapping only its source, and saying something in the
conversation when playback is refused instead of doing nothing. The served script was re-parsed under
`new Function` after the change, which is now the routine check.

**Voice loop tuned again, 20:30.** Three complaints, one cause each. The 1.1 s pause cut him off
mid-thought, so it is 3 s and the timer only arms after real speech. The microphone moved beside Send
on the right, where his thumb is. And the transcript no longer travels through the form at all: it goes
into a `sendText(text)` function, so whether the box holds focus has stopped being a precondition for
anything. The mic tap also returns focus to the box inside the same gesture, so the keyboard should stay
up instead of needing a second tap. Served script re-parsed after the change; one restart for the batch.

**Invented answers stopped at the door, and conversation mode on, 20:50.** Asked for the spot price of
gold, the appliance said "$1,850". That was the precise gap PHILOSOPHY section 5 records: any message
without a personal keyword goes to the fast path and is answered from the model's weights. A live
figure is now refused deterministically before that path — price, cost, exchange rate, weather, news,
score, quote, market price — with an offer to search instead, because the number is in neither his
records nor the model. Verified: the question returns the refusal, and the protein question and a
casual greeting still answer as before. It is a net, not a proof: a world fact asked in words outside
that list will still reach the weights, and that is the remaining I2 distance.

Conversation mode: one tap opens the microphone, and it then cycles by itself — listen, end after three
seconds of quiet, transcribe, send, speak, listen again. The recorder is stopped before the request
goes out, so his own reply is never recorded, and the microphone reopens on the audio element's
`ended` event, which is what makes the loop conversational rather than three taps per turn. One more
tap closes it for good.

**Search that actually searches, 21:10.** He kept asking for the gold price and being told search was
enabled. The cause was routing: search fired only when the message *began* with "search", "look up" or
"google", so every ordinary phrasing fell through to a canned line. Now an explicit verb anywhere in
the sentence searches, and so does a question about a live figure — the owner's ruling that such a
question is itself the request (I1 permits what he asks for; nothing fans out on its own). Answers are
labelled "From the web, not your records". Query building had to be fixed too: "spot price of gold"
returns three hits in 1.2 s, "what the spot price of gold is per ounce" returns none, so the asking is
stripped and the copula clause cut.

Measured after the change: transcription 3.9 s warm for 4.4 s of audio, 6.8 s cold including the model
load; search 1.2 s; record answer 5.8-6.7 s; casual 0.18 s. The transcription model is now selectable
(`JEEVES_STT_MODEL`, default `small.en`) so `base.en` can be tried without a code change. Silence
window is 2.5 s.

**Scaled down, on his instruction, 21:25.** The capability block is out of the record path — it stays
where a capability question actually lands, and nowhere else. A health question's prompt fell from
1488 to 1253 tokens and the answer from 5.8-6.7 s to 4.75 s, measured three times. That is the trim
that was on offer, and it is now the rule: reduce scaffolding where it is safe rather than add a guard
to compensate for the model. The rest of the distance is the model tier (PL-47).

One number left unexplained and not guessed at: the first record question after a restart still costs
about 16 s, even though the embedding warm-up completes at 12.5 s and only retrieval is warmed. The
record path evidently loads something else on first use. It is worth pinning, but not by restarting
the service while he is using it.

**The four fixable things, done while he was away, 2026-12-02.** No user on the box, so restarts were
free and each change was tested before the next.

*Wellness capture.* Two faults, both in `modules/wellness/module.py`. Substring matching meant "the
future state" was logged because "state" contains "ate", so a sentence about the model became a health
entry; and any ambient speech with a signal word in it was captured, which is how a Bowie lyric ended
up in the record. Matching is now on word boundaries, an entry needs a first-person statement or an
explicit logging phrase, "back" is gone as a bare signal (it matched "come back to that"), and an entry
that came from a watch or an app is tagged "(as reported)" so a later answer never presents a report as
a measurement. Seven cases tested, including a lyric and a France sentence; all as intended. The four
entries my own tests wrote into the record were removed by exact text, and the pre-existing false
entries from the substring bug went with them — the log now holds seven entries, all of them things he
actually said.

*Time.* Three pieces and no migration: `standing_rules()` opens with the date and time; `memory.json`
gained a parallel `times` map so stored strings and every existing reader are untouched, and each
remembered line is offered to the prompt with its age ("just now", "yesterday", "6 days ago"); and the
greeting reads the last timestamp in `transcript.jsonl` to say when he was last here. Verified: "The
current date and time is Wednesday 02 December 2026, 08:54", and the greeting reporting "You were last
here yesterday."

*The PWA.* `/manifest.webmanifest` built from the identity name, `/sw.js` a deliberate no-cache service
worker, 192 and 512 icons generated from `favicon.png` with PIL, head tags for iOS and Android, and the
four new paths exempted from the auth gate so a signed-out phone can still install. Served script
re-parsed after every change.

*The certificate.* `~/ssl/rootCA.pem` is now served at `/rootca.pem`, certificate only, so the phone
work is a URL and two taps rather than a file transfer. M3 stops being blocked on a cable.

The unexplained sixteen seconds is explained: the first request was racing the 12.5 s retrieval warm-up.
Asked again after fifteen seconds the same question takes 5.6 s. Nothing to fix; wait for the warm
before the first question after a restart.

**Open.** The off-device copy waits on the annex board, per the owner's ruling on LUKS (decision
above, PL-46). Until then the only archive copies are on the same NVMe as the data.

**Closed out the same evening.** Three things finished while the appliance was still quiet.

Retention had never run anywhere it could be seen doing nothing. `selftest` now takes three extra
snapshots with `KEEP=2` and asserts two archives, two checksums, no orphaned `.sha256`; the prune
fired twice and the run passes in 9.5 s.

PL-32 was wrong, and the wrongness was load-bearing. It said `JEEVES_PASSWORD` could be removed from
`~/.env` once `auth.json` existed. It could not: the start guard at `jeeves_web.py:1419` tested the
environment value, not the verifier, so cutting the line would have left the appliance refusing to
boot with no way in from the network. The guard now accepts `jeeves_auth.has_password()` or the
environment value — the same protection for a fresh install, and no plaintext credential needed once
a verifier exists. The line is gone, `~/.env` is 48 bytes of host and search flag, and login was
re-proved with the same password afterwards, including the wrong-password refusal.

The Windows working copy was brought back into line rather than left as a museum piece: it now
fetches and compares against `origin/main` instead of a commit from November, so `git diff` shows
what actually differs from the deployed board. That surfaced a missing `.gitattributes` on that
copy, restored from the repository. The four deleted modules are gone from Windows too, so no future
scp list can resurrect them.

Last, a fault found by asking the appliance a question rather than by reading code: "how many entries
are in my data lake" was refused, because the deterministic inventory route keyed on `what`/`which`/
`list` and not on `how many`, so the question fell through to the grounded-answer path and was
honestly declined. `count`, `number of`, `size of` and `how much` are now triggers too. Verified:
the question answers with the real inventory (132 records, sources named) and "what is my protein
target" still answers from the records rather than the inventory, so the widening did not overreach.

### 2026-11-30 — Session 4: from dormant to usable

Started from a repo whose entry point could not even parse. Ended with a working appliance.

Module tree built and migrated: `settings`, `wellness`, `lake`, `memory`, with honest stubs for
crypto, stocks and email. Sidebar, capabilities and greeting brief are all derived from what loads.

Lake: ARKIV's token-based chunker and hybrid retriever ported in, source authority weighting added,
file uploads across txt/md/csv/json/log/html/pdf/docx/doc/odt/rtf, multi-file ingest, per-source
delete and clear. Real health corpus ingested (45 chunks) and answering correctly.

Voice: Piper `en_GB-alan-medium` speaking locally, `faster-whisper small.en` transcribing locally,
microphone button, cloud voices explicitly excluded.

Memory: recent statements kept verbatim after a model-based summariser invented a fact; "what did I
tell you" answered deterministically. Transcript persisted and restored on load.

Trust: scrypt verifier, lockout, CSRF origin checks, secure cookies; single-user by design, no
password recovery, no audit trail of corrections by explicit decision.

Grounding: figures in record-based answers are checked against the supplied context and refused if
unmatched. Memory and lake management are both operable from the browser.

Deleted: `dashboard_module.py`, `wellness_module.py`, `trading_blueprint.py`, `trading_routes.py`;
899 lines of code that looked alive and was not.

**Open.** The 3B remains the limiting factor (PL-30, PL-43). Trading and email are next by roadmap
(M7, M6-era). `HANDOVER.md` carries the operational detail for whoever picks this up.

### 2026-11-29 — Session 3: modules, health corpus, auth

The appliance stopped being a single file. `modules/` now carries `settings`, `wellness` and `lake`,
with the sidebar, self-knowledge and briefing all derived from what loads. Built the chat-first UI,
the speaker toggle, and a password gate.

Ingested the real health corpus: `health-data-export.md` (26 chunks) and `handoff-health-check.md`
(19 chunks), with ARKIV's token-based chunker and hybrid retrieval ported in. Measured the 3B's
limit directly: three chunks and it denies holding a figure it was shown; two works.

Standing health rules moved into `~/.jeeves/health-rules.md` and are injected on every turn, with an
editor on the Health page. Verified: refuses to suggest more fibre, does not run safety checks,
records a bad day from ordinary conversation.

Authentication hardened for a single owner: scrypt verifier, lockout, CSRF origin checks, secure
cookies, change-password in Settings. Weight trend drawn from the ingested table and reconciled
against the document's own arithmetic.

Retired the legacy `wellness_module.py` and removed four route duplicates from `dashboard_module.py`
that had never executed, because the app's copies were registered first.

**Open.** `dashboard_module.py` still carries the tabbed `/dashboard` page and its own crypto and
trading endpoints; the fast path in `/chat` still answers casual messages without a source. Both are
the remaining distance between the code and the Philosophy.

### 2026-11-29 — Session 2: first real boot on the board

The entry point had never run. `py_compile` on first execution found an `IndentationError` at
`jeeves_web.py:545` — an `else:` branch containing only a comment — present in the published
commit `98aeb4b`. Removed the dead branch; `compileall` then passed on all 31 modules.

`pycoingecko` was the only missing dependency; the venv already had Flask 3.1.3, ChromaDB 1.5.9,
sentence-transformers 6.1.0 and **torch 2.14.1+cpu**, so embeddings run on CPU regardless of board.

Measured on the target board: HTTP 200 on 8443 with TLS off, then mkcert certificates issued into
`~/ssl` and HTTPS verified through the real chain. Idle RSS 73.9 MB, 508 MB after the first
lake-aware request. Stopped the test process afterwards to leave the shared board's memory free.

Also fixed the transport, which had been corrupting diffs: Windows CRLF was making every file look
fully rewritten. Added `.gitattributes` with `* text=auto eol=lf` so normalisation happens at
`git add` instead of in a `sed` step I would otherwise have to remember.

**Open.** Root CA still needs installing on the phone and tablet (M3). The three `.service` files
still say `User=drinrin`/`/home/drinrin` and cannot start on this board — needs a sudo install, and
is not yet a milestone row.

### 2026-11-23 — Session 1: audit, board sizing, protocol

Read the whole tree without changing code. Produced `PROJECT-STATE.md`: entry point and reachability,
fifteen Python files plus one static asset that nothing imports, runtime demand (~2 GB resident today,
~5 GB with a Q4 3.8B second model, ~18 GB for a 14B at 32k context), eight things that were mid-flight
when the card failed, `config.py` variable inventory and the unauthenticated-dashboard exposure, and
three ordered recommendations.

Then sized the 8 GB board against the intended 7B/14B roadmap, corrected the earlier "AGX buys
nothing" conclusion, and recorded storage, backup, Telegram and VPN decisions as they were taken in
conversation. Adopted the three-document protocol and the naming convention.

**Open.** M2 is the only milestone that can move next without a decision from the owner. M12 needs the
CGNAT fact. The working copy on this machine is the only copy of the project; nothing has been staged
or committed this session.
