# Parking Lot — Jeeves

Things that are real, worth fixing, and not the task at hand. The purpose is to keep them from being
lost without letting them pull focus. Nothing is deleted from here; it leaves only by being promoted
into a milestone in `PROJECT-DELTA.md`, or by an explicit "won't do" with a reason.

**Rules.** One row per item. The revisit trigger must be a condition, not a date — "when the PWA work
starts", not "next month". Severity is a guess, not a promise: LOW means "no user-visible harm today".

| ID | Item | Why it is parked | Revisit trigger | Severity |
|---|---|---|---|---|
| PL-01 | `mirror_service.py` references `config.AI_NAME` without importing `config`; its own `except` hides the `NameError` | Orphaned module, nothing imports it | When the mirror routes are consolidated, or the module is deleted | LOW |
| PL-02 | `jeeves_chat.py` has `/crypto-halt` and `/crypto-resume` defined twice, verbatim | Dead code; second pair unreachable | When the command router is next touched | LOW |
| PL-03 | `/crypto-strat_read` calls `json.dumps` without importing `json`, so it always returns `[]` | Bare `except` hides it; no functional loss today | With PL-02 | LOW |
| PL-04 | `email_skill.py` sends to an undefined `YOUR_PROTON_EMAIL` | Module is orphaned pending M6-era email work | When the email tab stops saying "Coming Soon" | LOW |
| PL-05 | `extract_facts_worker.py` docstring claims a systemd timer every 15 seconds that does not exist | Behaviour is correct-ish without it; doc lies | When the summariser loop is rebuilt for M8 | LOW |
| PL-06 | Two credential stores: `keychain.py` (`~/api_keys.json`) and `dashboard_module.add_api_key` writing the same file by a different route | Tied to the auth work; fixing now would be redone | During M4 | MED |
| PL-07 | `persona.txt` (73 bytes, tracked) versus `~/jeeves_persona.txt` as used by code — two names for the persona | Confusing but harmless; deployment copies the right one | When install docs are written (M9) | LOW |
| PL-08 | `demo.html`, `landing.html` and `static/trading.js` are unreferenced by any live route or template | Superseded by the PWA consolidation | During M6 | LOW |
| PL-09 | Triple definition of `/trading_refine`, `/trading_save`, `/trading_reload`, `/trading_reset` across `jeeves_web.py`, `dashboard_module.py` and `trading_blueprint.py` | Deletion belongs with the crypto-path collapse | During M7 | MED |
| PL-10 | `ask_llm` caps replies at `max_tokens=120`, which can truncate a legitimate answer mid-sentence | The voice guard wants 1–2 sentences, so it may be intentional | When the voice guard is revisited | LOW |
| PL-11 | UI polish: fonts, spacing, the dark palette, button sizing across three UI copies | Cosmetic, and would be redone by the PWA shell anyway | After M6 | LOW |
| PL-12 | Live Coinbase ordering (`broker.py` + `adapters/coinbase.py`) has never been exercised against the real API in this tree | Needs real keys and a decision in M7 | During M7 | MED |
| PL-13 | 2 TB NVMe upgrade available, not taken | Money, not engineering; 1 TB already sufficient | If model zoo or media ingestion outgrows 256 GB | LOW |
| PL-14 | `requirements.txt` still missing though README instructs its use | Trivially fixed, but belongs with install work | M9 | MED |
| PL-15 | Chroma directory is plaintext with no export path | Blocked behind M4/M5 auth and encryption decisions | During M5 | HIGH→promoted if lake holds health data before then |
| PL-16 | Behaviour when the tunnel drops: PWA offline handling, queued writes, stale cache of health data | Depends on the PWA existing | During M6 | MED |
| PL-17 | Mass rename of surviving modules to `jeeves_<domain>_<role>.py` (21 files plus every importer) | Renaming files that M6/M7 will delete is wasted diff; new files already conform | As a byproduct of the M6/M7 deletions, not as its own task | LOW |
| PL-18 | `torch 2.14.1+cpu` — embeddings run on CPU, never the GPU, on every board | Correct for now; swapping to a CUDA build risks the shared venv | When lake latency becomes the bottleneck, or on the NX rebuild | MED |
| PL-19 | `jeeves-env` is shared with Client-Demo, which is serving on port 5000 | A dedicated venv is cleaner but a pip `torch` on aarch64 is the wrong wheel | When the board stops having to run both products | MED |
| PL-20 | 355 pending OS updates, incl. 333 security | Not mid-milestone work, and a reboot would drop the running products | A maintenance window with the other services stopped | HIGH |
| PL-21 | Add a syntax gate (one `compileall` line) to the push routine | The only reason the `else`-bug survived to a live board is that nothing checked | Next time the commit routine is touched | LOW |
| PL-22 | Left-hand sidebar with module nav (stocks, crypto, health, email) | Owner wants it but not yet; the single-pane chat is the priority | After grounding work settles | LOW |
| PL-23 | Voice quality: replies use the browser's `speechSynthesis`, which sounds synthetic | Now prefers a local en-GB voice at rate 0.94, and refuses cloud voices (Google's and Edge's "natural" sets render server-side, which would send health text off the machine). The engine itself is still the ceiling | Proper fix: local TTS on the board. `piper-tts` with an `en_GB` voice model (~60 MB), a `/tts` endpoint returning WAV, and the page playing it instead of speaking | MED |
| PL-24 | Whisper for voice *input*, entirely on the device | Non-negotiable: dictation must not leave the board, same rule as speech output. `whisper.cpp` with a quantised `small.en` or `base.en` model is the route (~75–500 MB), driven from the browser with a record button and a `/stt` endpoint | When the voice loop is next touched | MED |
| PL-25 | Two remaining `get_or_create_collection(..., embedding_function=...)` call sites in `lake_utils.py` that can hit the same function-mismatch error | Only the wellness writer is patched; the others fail the same way when the persisted function differs | Next time lake writes fail with a `ValueError` | MED |
| PL-26 | Wellness entries store the raw command text, prefix included ("add to wellness two eggs...") | Cosmetic, and it pollutes later search | Next touch of the wellness handler | LOW |
| PL-27 | Lake ingest failures surface only as a redirect message (a `NameError` hid inside it for one cycle) | Caught only because the ingest was tested end to end | Next touch of the lake route: log the traceback | MED |
| PL-28 | Existing lake content was chunked by the old character splitter, so it has no heading prefixes and retrieval quality is capped | Re-ingesting would improve it, but the source documents must be found first | When the documents behind `Demo_Labeler_Manual.txt` and `midwest_precision.txt` are located | MED |
| PL-29 | Source precedence is prompt-level only: the export and the handoff disagree in places, and "prefer health-handoff-current" is instruction, not enforcement | It has held on every test so far, but a silent wrong number is exactly the failure this project cannot afford | Before launch, or at the first conflicting answer that matters | HIGH |
| PL-30 | The 3B model denies facts when given three chunks; correct answers return at one or two | Worked around by retrieving two; the real fix is a larger model | On the NX / 7B milestone (M10) | HIGH |
| PL-31 | No password recovery path: a forgotten password means editing `~/.jeeves/auth.json` from a shell, and five wrong attempts locks an address out for 15 minutes | Acceptable for an appliance the owner has physical access to | If a reset is ever needed without shell access | MED |
| PL-32 | `JEEVES_PASSWORD` remains in `~/.env` in plaintext, now used only for first-run bootstrap | Removing it is safe once `auth.json` exists, and worth doing | Whenever he next edits `~/.env` | MED |
| PL-33 | No second factor (TOTP) on the login | One password in a vault was the explicit design | If the appliance is ever reachable from outside the LAN | LOW |
| PL-34 | Health module should ingest from wearables and activity apps: Apple Watch, Pixel Watch, Strava and similar | Owner wants it; not scheduled. The sources differ sharply: Apple Health has **no cloud API** — it is an `export.zip` with a large XML file, imported by hand or via a phone shortcut; Pixel Watch data arrives through **Health Connect on the device** or Google Fit's cloud API; Strava is a proper **OAuth2 API** with refresh tokens and rate limits | After the launch path is stable; start with whichever device he actually wears | MED |
| PL-35 | Wearable imports raise an I1 question needing an explicit decision: pulling from Strava or Google Fit sends an authenticated request outward and returns location and heart-rate data about him | Owner's ruling: data already handed to those clouds cannot be un-leaked, so the aim is not to sanitise it but to stop anything new leaving this device. Allowed when he asks, never as silent background sync | When PL-34 is scheduled | MED |
| PL-36 | Imported device data needs unit handling, de-duplication against manual entries, and an "as measured" tag so a watch's resting-HR estimate is never confused with a counted pulse | Cheap to design in, expensive to retrofit | When PL-34 is scheduled | LOW |
| PL-37 | Email: Proton Bridge is the blocker — it needs a GUI application running, which he could not get working headless on the board | Interim is a Gmail account whose credentials belong in the keychain, never in the repository; IMAP and an app password are the likely route | When the email module is scheduled (M6-era) | MED |
| PL-38 | Stocks must be rebuilt around **Alpaca** (paper first), not extended from `trading_advisor.py` | The existing `main()` raises `NameError` after the first run of a day and its loss limit is a placeholder; patching it would preserve the wrong shape | With M7, alongside the crypto collapse | HIGH |
| PL-39 | Crypto needs rebuilding rather than reviving: three generations exist and none is trusted | Owner's call after seeing the code; the adapter pattern in `adapters/` is the only part worth keeping | With M7 | HIGH |
| PL-40 | Sidebar exists only on the chat page; module pages rely on the browser back button | Inelegant, and it will feel worse as modules multiply | Next UI pass: either a shared rail on every page or a persistent "back to chat" strip | MED |
| PL-41 | Conversation memory is shallow: each turn retrieves from the lake but nothing summarises the session, so depth depends entirely on retrieval | The 2048-token context is the binding constraint; a rolling summary would buy more continuity per token than more chunks | After the model tier decision (M10), or sooner with a cheap local summariser on the 3B | HIGH |
| PL-42 | Short boilerplate chunks (a document's title block) can outrank substantive sections on keyword-rich queries | Authority weighting made it visible: the handoff header scores high because it is short and repeats the query's terms | Next retrieval tuning pass: length normalisation or a heading-match bonus | MED |

**Not parked, deliberately:** the unauthenticated dashboard, the missing loss limit, the silent 8081
failures and the three coexisting crypto paths are mission-critical and live in `PROJECT-DELTA.md`
milestones M4, M7 and M8. The parking lot is for what is left after those.
