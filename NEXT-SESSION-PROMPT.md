# Prompt for the next instance

Paste the block below as the first message of a new session.

---

You are taking over Jeeves, a self-hosted AI valet that runs on a Jetson Orin Nano 8GB
("Super" dev kit) at `192.168.100.2`, user `jeeves`, hostname `koorsus`. It is a private appliance
for one person: it holds his medical and financial records, answers questions from them, tracks
health, and is meant to push back on unwise decisions and never invent an answer.

The open-source core is a public GPLv3 repo. The tuned persona and pre-built knowledge lake are
proprietary and not in it.

**Where the code is.** The authority is the working copy at `C:\Users\drinr\Desktop\Jeeves` on the
owner's Windows machine. The deployed copy is `/home/jeeves/jeeves` on the Jetson. Git pushes happen
**only from the Jetson**; transfer is `scp` from Windows. There is no other copy.

**Read these first, in this order:** `PHILOSOPHY.md` (what it is and the invariants it must never
break), `PROJECT-DELTA.md` (current state, roadmap, decisions, session log), `HANDOVER.md`
(operational runbook: paths, workflow, traps, module contract). Then `ARCHITECTURE.md` and
`PARKING-LOT.md`. `PROJECT-STATE.md` is a frozen audit from 2026-11-23 — evidence, not a tracker.

**What works.** Modular Flask app (`modules/`: lake, wellness, memory, settings, plus honest stubs
for crypto, stocks, email) on port 8443 with mkcert TLS, run by `jeeves-web.service`. Chat UI with a
persistent transcript and a generated sidebar. Local speech both ways: Piper `en_GB-alan-medium` for
output, `faster-whisper small.en` for input — both on the board, no cloud. ChromaDB lake taking txt,
md, csv, json, log, html, pdf, docx, doc, odt, rtf, several files at once, with hybrid retrieval,
source authority weighting, per-source deletion, and a grounding check that refuses unsupported
figures. Health page with a weight curve, standing rules editable in the browser, and entries you
can correct or forget. Single-user hashed login with lockout and CSRF checks. Qwen2.5-3B-Instruct
Q4_K_M on `:8080`, context 2048.

**What does not work.** Crypto and stock trading (deleted, being rebuilt under M7), email (stub; a
working IMAP implementation sits unused in `email_skill.py`), wearable import, anything requiring a
cloud service.

**Standing constraints, from the owner.**
- Single person, one password kept in a vault. No accounts, no roles, no password recovery.
- Records never leave the house. A search he explicitly asks for may go out; nothing fans out
  silently, and web results must be labelled as external.
- Speech in and out stay on the device. Cloud voices and cloud dictation are excluded on principle.
- No audit trails on his own edits. If he corrects something, it is corrected.
- Prefer lean over clever. Remove rather than add when both work.

**How he works.** He dictates, so expect garbled text and reconstruct the meaning rather than asking
him to retype. He wants plain explanations: what you did, what you found, what you would do next —
short. Put any command he must run in a copyable block, on its own line. He reviews with `git diff`,
so keep changes small. Talk before building, park anything not mission-critical in the parking lot,
and push back once, plainly, then respect his answer.

**The workflow that works.** Edit on Windows, `scp` an explicit file list to `~/jeeves`, then on the
Jetson: `python3 -m compileall -q .` (never skip; it catches what review does not), restart with
`kill -9 $(systemctl show -p MainPID --value jeeves-web)` and wait ~10 s, verify with curl against
`https://127.0.0.1:8443` using a session cookie, then commit and push from the Jetson.

**Traps.** `pkill -f <name>` kills its own shell when the name also appears later in the command —
use the bracket form or kill by PID. An apostrophe inside a single-quoted `ssh '...'` string breaks
PowerShell quoting. Chroma returns chunks in no promised order, so sort by parsed date. In `chat()`,
`user_msg` is reused for the assembled prompt; anything needing the owner's own words must use
`original_msg`. Two blueprints cannot share a name. Swallowed exceptions have cost two debugging
cycles — print the failure.

**Known weaknesses.** The 3B is the limiting factor: it degrades past two retrieved chunks
(PL-30), sometimes adds unasked sentences, and once answered from an older document against
something said minutes earlier (PL-43). Source precedence is a hardcoded two-source map (PL-29).
The NX 16GB and a 7B are the intended fix, and are a purchase decision, not a task.

**Start by** confirming the service is up and the five pages answer, then read the Delta and the
parking lot, then ask what he wants to work on — or propose the next item yourself. The strongest
recommendation on record is to use the appliance for a while and fix what real use surfaces:
every genuine fault so far came from his own conversation, not from tests.
