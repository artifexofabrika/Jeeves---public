# Architecture — Jeeves

Structure, not theory. `PHILOSOPHY.md` says what Jeeves is; this says how it is built. When the
code and this document disagree, one of them is wrong.

## The rule

Nothing important lives in one file. Each capability is a module with its own folder, its own
routes, its own storage, and a declared shape. The core knows how to load modules and how to talk
to a model; it knows nothing about what a module does.

## The module contract

Every folder under `modules/` contains `module.py` exposing a single instance named `MODULE`:

- `id` — short slug, matches the folder: `wellness`, `email`, `trading`
- `label` — human name for the sidebar: "Health", "Email"
- `register(app)` — attaches its blueprint. A module that has no HTTP surface does nothing.
- `capabilities()` — one short sentence: what this module holds or does. Feeds the self-knowledge
  block automatically.
- `brief()` — one short clause for the morning briefing, or empty string. Must be true or absent,
  never aspirational.
- `handle(text)` — optional. Return a reply string to claim the message, or `None` to let it pass.
- `capture(text, reply)` — optional, called after every exchange. Store what is worth keeping and
  return nothing. This is how "I have had a hell of a day, my back is acting up and the boss lost
  his mind" reaches the health record without him filing anything. A module decides what is
  signal; the core does not.

`capabilities()` and `brief()` are the two methods that make the whole design worth having. The
model's knowledge of itself, and its answer to "what have you got for me", are *derived from the
modules that actually loaded*. A capability cannot be claimed unless a module declares it, and
cannot be denied while one does.

## The tree

    jeeves/
      core/            app factory, auth, LLM client, prompt assembly, UI shell
      modules/
        __init__.py    loader: Module base class + discovery
        settings/      identity: self_name, user_name, user_address
        wellness/      health log: food, symptoms, mood, medication, sleep
        datalake/      ingestion, retrieval, memory commands      (to build)
        email/         IMAP/SMTP, triage                          (to build)
        trading/       paper crypto, stock advisor, kill switches (to build)
        persona/       the Mirror: voice, feedback, refinement     (to build)
      jeeves_web.py    thin entry point: load, register, serve

Module folders are snake_case; each holds `module.py` plus whatever else it needs. A module may
import from `core` but never from another module — if two modules need the same thing, it belongs
in `core`.

## Identity and customisation

One store at `~/.jeeves/settings.json`, never in the repository:

- `self_name` — Jeeves, Woodhouse, Beeker, Jarvis
- `user_name` — the owner's actual name
- `user_address` — Sir, Master, Dude, Randy, anything

These are injected into every prompt as *"You are {self_name}, valet to {user_name}, who prefers to
be addressed as {user_address}"*, into the page header and title, and into spoken replies. Defaults
come from environment variables so a fresh install works with no file at all. The Settings module
gives a page and two chat commands: `/call me Randy`, `/your name Woodhouse`.

## The briefing

A greeting is not small talk; it is the moment the valet reports. On a greeting the core returns a
pleasantry followed by the brief of every module that has something to say, and then stops. If no
module has anything, it says so plainly and asks what is on his mind rather than inventing status.

    "I am well, thank you. Two wellness entries logged this week, none yet today. Nothing else
     waiting, sir."

The brief is also available on demand: `/brief`.

## Migration order

The app keeps running at every step. Each move is finished, tested on the board, and pushed before
the next begins.

1. **Loader, `settings/`, `wellness/`** — identity works end to end, briefing has real data.
   Next inside this step: move the add/retrieve handlers out of the core, and give `wellness/` a
   `capture()` so a passing remark about a bad day is recorded without being filed by hand.
2. **`datalake/`** — ingestion, retrieval, `/forget` family. The largest carve-up.
3. **`email/`** and **`trading/`** — last, because M6 and M7 already schedule them for collapse.
   They move once, into their final shape.
4. **`core/`** — extract the app factory, auth and prompt assembly from `jeeves_web.py`, leaving an
   entry point of roughly fifty lines.

## What is deliberately not here yet

No plugin marketplace, no hot reload, no per-module permissions, no schema versioning for module
storage. Add them when a second person runs this, or when a module needs to be swapped without a
restart. Both are guesses today.

## The test of the design

Adding an email module should require writing one folder and touching no other file. If adding a
module means editing the core, the contract has failed and this document needs changing.
