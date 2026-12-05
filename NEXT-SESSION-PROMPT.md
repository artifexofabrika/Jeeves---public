# Next session prompt: Jeeves / Amanuensis, written 2026-12-05

Take over a working appliance, not a broken one. Read `PHILOSOPHY.md` first, then
`project-delta.md`, then `HANDOVER.md`. Filenames are case-exact: uppercase for those two and
`ARCHITECTURE.md`, `README.md`, `NEXT-SESSION-PROMPT.md`; lowercase for `project-delta.md`,
`project-state.md`, `parking-lot.md`.

## The three names, settled

- **Product name: Amanuensis.** Spelled a-m-a-n-u-e-n-s-i-s. The site, cards and anything a
  customer reads. He is aware it is hard to spell and say, and has decided anyway.
- **The appliance in his house answers to Beeker.** Spelled B-E-E-K-E-R. It appears nowhere
  public. The nameplate is engraved with whatever the owner calls his, which is a selling point,
  not a problem.
- **The code keeps the name Jeeves** until a single rename pass at the end: repository, `~/jeeves`,
  `jeeves-web.service`, `/mnt/jeeves-backup`, docs. Decided, deferred, do not start it early.

## State, 5 December

Working and in daily use, on the Jetson Orin Nano 8GB at 192.168.100.2, tethered by Ethernet to
his laptop's dongle. Every claim below was verified on the machine, not assumed.

- Voice in and out, local: Piper speaks, faster-whisper transcribes. Conversation mode cycles on
  its own, stops after 2.5 s of quiet, sends, speaks, and listens again.
- Speech must name him; typed text need not. Unaddressed speech is dropped and leaves no trace.
- Transcription corrects Beeker and Amanuensis, which whisper otherwise writes as Beaker and
  aminuensis every time.
- Records questions answer from the lake and refuse invented figures. Live facts are searched.
  Search results are read and answered in one sentence, with a figure check; when no result holds
  the figure it refuses rather than guessing.
- Weather comes from Open-Meteo, 1.4 s, no model involved.
- Calorie totals are computed from the figures he actually stated, never estimated.
- It knows the date and time, and how long since he was last here. Memory entries carry age.
- Wellness capture no longer logs ambient speech. The record holds 7 real entries.
- Nightly backup at 03:45, 7 archives, each proved restorable, key escrow proved by hand.
- Site rebranded to Amanuensis, `amanuensis.html`, old path forwards with a meta refresh.

## Work queue, in this order

### 1. Rewrite manufacturing.html

**Work order:** `Desktop\Consulting\2-Brand\Website\workorder-manufacturing-restructure.md`, with
`manufacturing-page-restructure.md` (the reasoning) and `mockup-manufacturing.html` (the target,
already built, eight sections in order) beside it.

**Edit the repo copy, `/home/jeeves/koorsus-site/docs/manufacturing.html` on the Jetson.** The work
order names `Desktop\Arkiv\review\manufacturing.html`, which is a stale staging copy. He confirmed
the Desktop copies are staging and the repo on the Jetson is the authority. Getting this wrong
would undo live changes, as it nearly did once already.

Constraints from the work order that matter:

- Do not rename the file or change the URL. The consulting business card carries a QR code that
  resolves to `manufacturing.html`, and cards are being ordered.
- **No em dashes in anything a visitor reads.** He reads them as machine-written, and he is right.
  Also avoid three-item lists with a twist and "not X, it is Y" constructions.
- Match the mock-up's order and copy. Target order: opening, why this usually goes wrong, work with
  me, what the diagnostic includes, how an engagement runs, what you get to keep, why it matters,
  request a diagnostic.

One change awaits his yes: the `index.html` manufacturing card, retitled **Manufacturing** with the
body "Operational diagnostic, lean training and fractional leadership, plus the instruments that
keep the numbers honest afterwards." Ask him, do not assume.

Verify before calling it done: the diagnostic price is reachable without scrolling past an
appliance price, the H1 matches the business card, four services each with one price, the file still
exists at `manufacturing.html`, and a search of the file finds no em dash.

### 2. Tailscale, as a test rig only

He has a Pixel and no Apple device. Steps, once he has the account and the app:

```
sudo curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

Then in their admin console, MagicDNS and HTTPS certificates must both be on, or there is no
trusted certificate. Then proxy the app:

```
sudo tailscale serve --bg --https=443 https+insecure://127.0.0.1:8443
```

`https+insecure` because the app serves its own self-signed certificate behind the proxy.

Tailscale is for testing, not the product. For market he wants WireGuard and no third party. That
needs one fact: is his ISP connection a public IPv4 or CGNAT? Compare the router's WAN address with
an external "what is my IP". There is no IPv6 on his network, verified, so that route is out. With
no public address, shipping needs a relay he owns.

### 3. Streaming speech

The remaining "not conversational" part: Piper renders the whole reply before speaking, so there are
two to three seconds of silence. Split the reply into sentences, synthesise the first, start playing
while the rest render. This touches the one path that works reliably, so test with a browser, not
just a compile.

### 4. Soften the address gate if it annoys him

Conversation mode requires starting with his name. If a bare question is being dropped too often,
accept a question that begins with a known question word, or one arriving with no other voice heard
recently. Ask before changing it; strictness was deliberate.

## Measurements, so nobody re-derives them

- Records answer: prompt 1414 tokens, prefill about 510 tokens a second, generation 17 a second, so
  about 5 s warm. Casual questions 0.18 s. Weather 1.4 s.
- The LLM runs on the GPU (`-ngl 99`, CUDA build). Whisper and the embeddings run on the CPU:
  `torch 2.14.1+cpu`, ctranslate2 reports no CUDA devices.
- Memory: llama-server 3.5 GB, web process about 540 MB. Whisper unloads after 5 minutes idle.
  The embedding model warms at boot and takes 12.5 s, so wait 15 s after a restart before asking,
  or the first question pays for it.

## Traps that cost real evenings

- **No em dashes**, anywhere a visitor or customer reads. That includes my own prose to him.
- **Do not restructure a working page late in a long session.** Two broken pages came from that.
- **Parse the served JavaScript after any edit to the page.** There is no JavaScript engine on the
  board or on his Windows machine. Fetch `/`, wrap the inline script in `new Function` inside the
  browser tool, and read the result. A valid-looking script that is not permitted to play is still a
  broken appliance, which is how the spoken reply stayed broken for an evening.
- **The phone reaches the appliance only through his laptop.** The board is on 192.168.100.2 behind
  the laptop's connection sharing; the phone uses `https://192.168.2.49` through a port proxy on
  ports 443 and 8443, and only while the laptop is on. Android 16 needs a local network permission
  or every private address fails as though the server were down. Chrome refused even when granted.
  Firefox cannot trust a private CA at all. Brave works, including voice, even on the certificate
  warning.
- **Do not fight the private certificate install on Android.** The installer's file picker will not
  list a `.pem`, then would not list a `.crt`, then would not list it moved to internal storage. He
  was rightly angry about the time it took. The trusted certificate comes from the tunnel.
- **His Desktop copies are staging.** The authority for the site is `~/koorsus-site` on the Jetson,
  and for the appliance `~/jeeves` there too. Two Desktop copies of the site exist and one is stale.
- Session expiry: `/stt` and `/tts` now answer 401 in JSON, because the HTML login page being parsed
  as JSON was showing "Unexpected token <".
- Root oneshots have root's HOME. The backup wrote its status to `/root` for one run and the alert
  channel was dead while the journal looked perfect.

## How he works

He dictates, so expect garbled words and reconstruct the meaning rather than asking him to retype.
Plain and short: what you did, what you found, what you would do next. Commands go in copyable
blocks, one command per line. He reviews with `git diff`, so keep changes small and unrelated ones
out. Push only from the Jetson, scp explicit file lists, and run `python3 -m compileall -q .` every
time. Prefer lean over clever. Talk before building. Park what is not mission critical.

He pushes the site himself, deliberately, because it publishes to `artifexofabrika.com`. Commit
locally and hand him the one line.
