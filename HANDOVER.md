> Superseded by **HANDOVER-2026-12-10.md** in this directory, which is the current state.

# Handover — how to work on Jeeves

Read `PHILOSOPHY.md` first (what it is and what it must never do), then `project-delta.md`
(where we are against the roadmap), then this. `project-state.md` is the frozen audit from
2026-11-23 — evidence, not a tracker. `parking-lot.md` is everything deliberately not being done.

## Where things live

| What | Where |
|---|---|
| Working copy (authority) | `C:\Users\drinr\Desktop\Jeeves` on the Windows box |
| Deployed copy | `/home/jeeves/jeeves` on the Jetson (`koorsus`, `192.168.100.2`) |
| Git remote | `github.com/artifexofabrika/Jeeves---public`, SSH key already on the Jetson |
| Service | `jeeves-web.service` — `User=jeeves`, venv interpreter, `EnvironmentFile=-~/.env` |
| Port | **8443**, TLS with mkcert certs in `~/ssl/` |
| LLM | Qwen2.5-3B-Instruct Q4_K_M on `:8080`, ctx 2048, managed by `koorsus-llm.service` |
| Secrets | `~/.jeeves/` — never in the repo. `~/.env` holds only the bind host and the web-search flag; the password exists solely as a scrypt verifier |
| Backup | `backup/` in the repo; archives in `/mnt/jeeves-backup`; key `/etc/jeeves-backup.key` |

**Exact filenames, and keep the case.** Uppercase: `PHILOSOPHY.md`, `ARCHITECTURE.md`,
`HANDOVER.md`, `NEXT-SESSION-PROMPT.md`, `README.md`. Lowercase: `project-delta.md`,
`project-state.md`, `parking-lot.md`. `scp` with the wrong case silently creates a second file on
Linux — this has already forked the philosophy document and duplicated the parking lot once each.
Check both directions after any document edit: `ls -1 *.md` and `git ls-files "*.md"` must return
the same names, and a case-insensitive duplicate scan of the tree must return nothing.

`~/.jeeves/` holds: `auth.json` (scrypt verifier), `session.key`, `settings.json` (identity),
`health-rules.md` (standing rules), `memory.json` (recent statements), `transcript.jsonl`
(conversation), `voices/` (Piper model), `backup-status.json` (last backup result, read by the
Settings page and the greeting).

**Forgotten password.** `~/.env` no longer carries one, so the shell is the only route. From
`~/jeeves`, write a new verifier and restart:

    ~/jeeves-env/bin/python3 -c "import jeeves_auth; jeeves_auth.set_password('new-one', strict=False)"
    kill -9 $(systemctl show -p MainPID --value jeeves-web)

`auth.json` is inside every backup, so an archive is the other way back.


## Backup

`backup/jeeves_backup.py` — `snapshot`, `verify`, `restore`, `selftest`. `backup/README.md` is the
runbook; the load-bearing points are here.

- **The snapshot stops `jeeves-web`** for about a second (2 MB of lake plus state), copies, and
  starts it again before tarring or encrypting. Chroma straddles sqlite and per-segment files; a
  copy that catches one ahead of the other restores to an index that answers wrongly rather than
  failing. If anything fails, the service is restarted first and the failure reported second.
- **Verification is by use**, not by file size: checksum, decrypt, gzip CRC, sqlite integrity, then
  each collection opened and queried against the count recorded at snapshot time. About two seconds,
  no embedding model loaded.
- `selftest` proves the guards bite — it damages and truncates archives and fails if either verifies.
- **The key is not in the archive and not in the repo.** Lose `/etc/jeeves-backup.key` and thirty
  archives become noise; a copy belongs in the vault, and the copy should be proved against a real
  archive rather than assumed.
- A run by hand needs the venv: `sudo /home/jeeves/jeeves-env/bin/python3 backup/jeeves_backup.py verify`.


## Working on a live appliance

The owner uses this thing daily and notices every change in behaviour, so the cost of touching
working code is his, not yours. Three rules, learned the expensive way in session 5:

1. **Change only what he reported.** Not the neighbouring function, not the front end because you are
   already in the file. The chat page, the microphone and the speaker were all working; three edits
   to that page in one evening broke it twice and spent his patience.
2. **Say what you are about to touch, and what it can reach, before you touch it.** File, function,
   and which of the three paths he actually uses could be affected: typing, speaking, hearing.
3. **One restart per batch, and check all three paths after it.** Every restart costs him a
   twelve-second first answer and reloads both models, so a restart per small edit is a tax on him.

After any change to the page, reload it and exercise the microphone and the spoken reply, not just
the HTML. A valid script that is not permitted to play is still a broken appliance.

## Phone, certificate, and the home-screen app

**What actually matters on Android, learned the hard way 2026-12-02.** Three separate gates, all of
which look like "the server is broken":

1. **Android 16's local-network permission.** Chrome (and every app) must be granted access to private
   addresses before it can reach `192.168.x.x` at all — without it you get "this site cannot be
   reached" no matter how correct the URL is. It looks identical to a dead server.
2. **Chrome specifically refused even with the permission granted**, and so did Brave until it was
   granted; Brave then worked. Do not spend an evening in Chrome.
3. **Firefox for Android cannot trust a private CA** — it keeps its own certificate store — so the
   microphone and the app install will never work there. Use a Chromium browser.

Voice works in Brave even on the certificate warning, so **the CA is cosmetic for use** and only
required for the installed app and the padlock. The certificate is served by the appliance, so no
cable is needed. On each phone, open `https://<address>/rootca.pem` — accept the warning once — and
install it:

- **iPhone:** Settings shows "Profile Downloaded" → Install. Then Settings → General → About →
  Certificate Trust Settings → switch on full trust for the Jeeves CA. Without that second step iOS
  refuses the page, whatever the profile does.
- **Android (Pixel, Android 16):** Settings → search `cert` → Install a certificate → CA certificate →
  Install anyway → pick the downloaded file. The old path (Security → Encryption & credentials) has
  moved under **More security & privacy** and may not exist at all. To confirm it took: Settings →
  search `trusted` → Trusted credentials → **User** tab → `mkcert jeeves@koorsus`.

Then the app installs: Brave menu → **Install and create shortcut**; iOS Safari → Share → Add to Home
Screen. The manifest takes its name from the identity setting, and `/sw.js` deliberately caches
nothing — a cached health app shows yesterday's numbers.

Only the certificate is served at that path, never the key (`~/ssl/key.pem` stays where it is).

## The workflow that works

Git only pushes **from the Jetson**. Windows is for editing.

1. Edit on Windows.
2. `scp <files> jeeves@192.168.100.2:~/jeeves/` — an explicit file list, not `-r`.
3. On the Jetson: `cd ~/jeeves && python3 -m compileall -q .` — **never skip this**; three
   separate incidents this session were syntax errors caught here and nowhere else.
4. Restart: `kill -9 $(systemctl show -p MainPID --value jeeves-web)` and wait ~10 s.
   systemd restarts it. `sudo systemctl restart jeeves-web` also works but needs a password.
5. Verify with curl (see below), then commit and push **on the Jetson**.

`.gitattributes` sets `* text=auto eol=lf`, so CRLF from Windows normalises on `git add`. Before
that existed, every scp'd file showed as a whole-file rewrite.

## Verifying, without a browser

    curl -sk -c /tmp/cj -d password=<pw> -o /dev/null https://127.0.0.1:8443/login
    curl -sk -b /tmp/cj -o /dev/null -w "%{http_code}\n" https://127.0.0.1:8443/health
    printf '{"message":"what is my protein target"}' > /tmp/q.json
    curl -sk -b /tmp/cj -H 'Content-Type: application/json' --data-binary @/tmp/q.json \
         https://127.0.0.1:8443/chat

Judge answers against the health documents, not against plausibility. Spoiler baseline: protein
110–135 g/day aiming ~125, weight average ~243.5 lb, walking HR ceiling 115.

## Traps that cost time this session

- **No JavaScript engine exists on the board or on the Windows box.** The chat page's script is inline
  in `jeeves_web.py`, so a syntax error there breaks the microphone *and* the send button with no
  server-side trace. Syntax-check the served page before handing it over: fetch `/`, wrap the inline
  script in `new Function(...)` inside the browser tool, and read the result.
- **A new `Audio` object outside a user gesture is refused.** Piper played only the first reply because
  every reply constructed a fresh element; browsers permit the one that rides a tap and refuse the rest
  silently. Keep one element for the page's life, prime it inside a real gesture, and swap only
  `src`. An `Audio` failure that is only logged in the console is indistinguishable from a mute
  speaker.
- **Never put a `\u` escape in the page's inline JavaScript.** Python reads the template string first,
  so `\uD83D\uDD0A` becomes a lone surrogate and `/` returns 500 with a UnicodeEncodeError, and a
  truncated `\u` in a *comment* is a SyntaxError that stops the service compiling. Use
  `String.fromCodePoint(0x1F50A)`, or the `&#...;` entities the template already uses.
- **The first record question after a restart costs twelve seconds** while the embedding model loads.
  Startup warms it in a background thread for that reason; if a change removes that warm-up, the
  first answer after every restart pays it again.
- **A root oneshot has root's `HOME`.** The backup unit runs as root, so `~/.jeeves` resolved to
  `/root/.jeeves`: the first installed snapshot succeeded and the status file it wrote was invisible
  to the app, so the alert channel was dead while looking healthy. Anything the app must read needs
  its path taken from the manifest and the file owned by the directory it lands in; `selftest` now
  fails if that derivation regresses.
- **`pkill -f <name>` kills its own shell** if the pattern appears later in the same command line.
  Use the bracket form (`"[j]eeves_web"`) and keep the literal name out of the rest of the command,
  or kill by PID from `ss -ltnp`.
- **PowerShell quoting:** an apostrophe inside a single-quoted `ssh '...'` string breaks it. Write
  commit messages without apostrophes.
- **A blind replace across files** hit a `<title>` inside a Python `replace()` call and split a
  string literal. Compile after every bulk edit.
- **Chroma returns chunks in no promised order.** Sort by parsed date or you get an arbitrary
  "latest".
- **`user_msg` is reused for the assembled prompt** in `chat()`. Anything that needs the user's own
  words must use `original_msg`.
- **Two blueprints cannot share a name.** A collision crash-looped the service nineteen times.
- **Swallowed exceptions cost two debugging cycles.** Prefer printing the failure.
- **Case-sensitive filenames.** `scp PHILOSOPHY.md` created a second file beside the tracked
  `philosophy.md` because Linux is case-sensitive and Windows is not. Git tracked both, Windows
  could not show the duplicate, and the governing document forked into two revisions. Use the exact
  tracked case, and after adding any file check `git ls-files` for a case twin.

## The module contract as implemented

`modules/<id>/module.py` exports `MODULE`. Base class in `modules/__init__.py`:

    id, label, icon, order, path
    register(app)          # its own blueprint
    capabilities()         # one line, feeds self-knowledge
    brief()                # one clause for the greeting
    handle(text)           # return a reply to claim, else None
    capture(text, reply)   # after every exchange, for storage
    standing_context()     # injected into every prompt

The loader sorts by `order`, the sidebar and `/modules` are generated from what loaded, and
`standing_rules()` **composes** every module's contribution — taking the first silently dropped
memory.

Modules today: `lake`, `wellness`, `memory`, `settings`, plus stubs `crypto`, `stocks`, `email`.

## What is deliberately fragile

- The 3B model is the weakest part. It drops facts at three retrieved chunks (two is the working
  setting), occasionally adds unasked sentences, and once answered from an older document against
  something said minutes earlier. Capability questions and "what did I tell you" are answered
  deterministically for this reason.
- Source precedence is a hardcoded map in `modules/lake/retrieve.py` (PL-29).
- The venv is shared with Client-Demo on port 5000 (PL-19). `torch` is CPU-only (PL-18).
- 355 OS updates are pending, including 333 security (PL-20).

## If you only do three things

1. Read the Delta's current state and the parking lot, in that order.
2. Use the appliance for a while before building. Every real fault this session came from the
   owner's own use, not from tests.
3. Keep the compile-then-verify loop. It has caught what review did not.
