# Next session, 2026-12-10

For whoever picks this up. Read `HANDOVER-2026-12-10.md` first, then `SCOPE.md`,
then `docs/INDEX.md` and `docs/parking-lot.md`. This file is the queue, not the
state.

## Where it stands

The appliance the owner uses is `~/jeeves` on port 8443, behind
`https://koorsus.tail42bd57.ts.net`. It is committed locally and **not pushed**.
The rebuild is `~/amanuensis` on 8444, pushed to GitHub. Both carry the same
features; the appliance is the one that matters to him.

Today it gained: statements filed as records with a kind and a dose, paragraphs
split into items, figure questions answered from the record, market quotes for
named assets, weather places named rather than guessed, sources cited, recall
across three stores, a claim check, dry lines for jokes, a five-card Health tab,
calories from a table of portions, and a microphone that treats a press as
consent.

38 smoke checks pass on the appliance. The candidate's suite passes 40 against the
appliance with `SKIP_ASSETS=1`, and 40 against itself.

## The queue, in order

**1. Give `ask_llm` a token budget, then let the model read.** This is the agreed
change and the one that ends the treadmill. The evidence: the same paragraph,
same 3B, same prompt, at `max_tokens=120` produced JSON cut mid-item; at
`max_tokens=500` it extracted all eight of his foods with kinds, first time. The
pipeline should send the sentence to the model with a schema and room to finish,
validate every item against the original words (dose present, kind valid, text
non-empty), file what passes, and fall back to the rule splitter when the JSON is
malformed. Keep the rules as the fallback, not the front door. Expect the 3B to be
weak on ambiguity and fine on extraction.

**2. One statement per food per day.** His 15:09 and 17:56 paragraphs describe the
same day, so calories read 1,852 when the truth is nearer 1,580. Deduplicate per
food, latest wins. A per-line version cost the potato and its cheese, so do it per
food with the validator from item 1 in place.

**3. The microphone, with a trace.** It died on him once and no trace was captured.
The page sends its last forty events with every clip:
`journalctl -u jeeves-web | grep "STT trace"`. Ask him to reproduce, then read the
events instead of guessing. A stuck recorder no longer swallows the press, which
was one candidate cause.

**4. The installed app.** Pixel Launcher crashes when he tries to add it. The
manifest is valid and `no-store`; all four icons are the size they claim. Firefox
cannot install web apps at all. Brave is the browser that has worked on this
appliance, and installing from the tunnel URL is the only route that survives him
leaving the house.

**5. Only then, the cut-over.** `amanuensis-web.service`, the data copied once from
`~/.jeeves` to `~/.amanuensis`, and one real conversation on his phone. That is a
restart he has to ask for.

**6. The bigger hardware.** He intends to move to a 7B or 14B. The plumbing built
today is what that upgrade plugs into: the two model moves, the validator, the
records, the tables. Nothing about the move is a rewrite if item 1 is done.

## Traps, all of which cost time today

- **`ask_llm` caps replies at 120 tokens.** It truncates any structured reply. This
  is the single most expensive line in the code tonight.
- **A quantity cannot pay for two foods.** "two pieces of sourdough with butter"
  is two slices and one tablespoon. And a brand name is not a quantity: the "16" in
  "16 bean soup" priced as sixteen cups.
- **Same-day entries need the clock.** Ordering by date alone made two readings of
  the same day answer with whichever came first.
- **Speech was dropped silently.** A press is consent, and a dropped utterance now
  says so. Before that, the microphone "shuddered" because the reply was an empty
  string.
- **A dose belongs to the substance named immediately before it.** The row reads
  "ALCAR, B12 1,000 mcg" and it gave 1,000 to ALCAR.
- **Questions were filed as health records** until the classifier learned "do you
  know", "which came", "what is" and the rest.
- **The installed app's label is fixed at install time.** Changing the name in
  Settings renames the page, not the icon.
- **No JavaScript engine on the board.** Parse the page in a browser, not with a
  compiler. `tests/browser/parse.html` and `tap.html` exist for this.
- **The candidate's suite needs `SKIP_ASSETS=1`** when pointed at the appliance,
  or two asset comparisons fail for reasons that are not faults.

## How he works

He dictates, so reconstruct the meaning rather than asking him to retype. Commands
go in their own box, labelled with where they run, and say plainly whether he needs
to run anything at all. No em dashes in anything a customer reads. Report in three
lines: what changed, what the tests said, what is next. He tests with friends over
the tunnel and asks whatever comes to mind, so expect questions no one planned for.

**Valet, not butler.** His correction, and it is the product's: a valet serves the
person, a butler serves a household. The pronunciation is the shibboleth, and the
people who know will know.

Wit is welcome and should be authored, not generated. One true dry line beats a
researched joke: asked which came first, it answers "The egg, sir. The first
chicken hatched from one."
