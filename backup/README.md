# Backup — snapshot, proof, restore

Invariant I4 says the record must be exported, encrypted at rest, backed up off
the device on a schedule, and that **the backup must be proven to restore**. This
directory is that obligation in code.

Two things are backed up: the Chroma lake at `/mnt/lake/index` and the state in
`~/.jeeves`. That is about 2 MB, which is what makes the method below affordable.

## What it does

    backup/jeeves_backup.py snapshot   # stage, encrypt, checksum, prune, record status
    backup/jeeves_backup.py verify     # decrypt an archive and prove it holds a working lake
    backup/jeeves_backup.py restore --to DIR   # unpack an archive somewhere
    backup/jeeves_backup.py selftest   # the whole cycle in a temp dir, plus the failure cases

A snapshot stops `jeeves-web` for a few seconds, copies the artifacts to a
staging directory, starts it again, and only then tars, encrypts and prunes.
The stop is deliberate: Chroma keeps its metadata in `chroma.sqlite3` and its
vectors in per-segment files, and a copy that catches one of them ahead of the
other restores to an index that returns the wrong document instead of failing.
No count check detects that reliably, so the copy is taken quiet. If anything
fails, the service is restarted first and the failure reported second.

Archives are `jeeves-<timestamp>.tar.gz.enc`, AES-256-CBC with a PBKDF2 key
derived from the key file, with a `.sha256` beside each. The newest 30 are kept.

## What `verify` actually checks

Not the file size, and not that `tar` exits zero:

1. the `.sha256` sidecar matches the archive;
2. the archive decrypts with the key file;
3. `PRAGMA integrity_check` on the restored `chroma.sqlite3` says `ok`;
4. every collection exists with the record count recorded at snapshot time;
5. each collection's vector index loads and answers a query (the query supplies
   its own vector, so the embedding model is never loaded — the check runs in
   about two seconds and needs none of the board's memory);
6. every `.json` and `.jsonl` state file parses, so a truncated transcript is a
   failure and not a surprise later.

`selftest` additionally proves the guards bite: it damages one archive and
truncates another and fails if either verifies.

## Install (needs root, one window)

The key is generated on the board, never committed, never inside an archive, and
a copy of it goes off the device the same day. Without that copy, thirty
archives become unreadable noise on the day the board dies.

    sudo mkdir -p /mnt/jeeves-backup && sudo chmod 700 /mnt/jeeves-backup
    sudo sh -c 'umask 077; openssl rand -base64 32 > /etc/jeeves-backup.key'
    sudo cp ~/jeeves/backup/jeeves-backup.service ~/jeeves/backup/jeeves-backup.timer /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now jeeves-backup.timer

Then print the key once, write it into the vault, and prove it opens an archive
from a different machine:

    sudo cat /etc/jeeves-backup.key

First run, watched by hand:

    sudo systemctl start jeeves-backup.service
    journalctl -u jeeves-backup -n 40 --no-pager
    systemctl is-active jeeves-web

## Restore drill

    sudo systemctl stop jeeves-web
    cd ~/jeeves && ~/jeeves-env/bin/python3 backup/jeeves_backup.py restore --to /tmp/restore-check
    ~/jeeves-env/bin/python3 backup/jeeves_backup.py verify   # reads the newest archive
    sudo systemctl start jeeves-web

A real restore means moving `/tmp/restore-check/lake/index` to `/mnt/lake/index`
and `/tmp/restore-check/state/.jeeves` over `~/.jeeves`, with the service
stopped, then verifying by use — one question whose answer is in the lake.

## What is not backed up, and why

- `~/.jeeves/voices/` — a 61 MB Piper model, re-downloadable, and 30 copies of
  it is 1.8 GB of nothing.
- `~/.env` — three lines including the bootstrap password. Retyped from the
  vault on a rebuild; an archive that travels should carry no live credential.
- the repository — git is its own backup, and `VERSIONS.txt` inside each archive
  records the commit the archive was taken from.

## Off the device

`/mnt/jeeves-backup` is on the same NVMe as the data. That protects against
deletion and corruption, not against the drive failing, which is why the
archives must also leave the house on a rotation medium. That export is the part
that needs the drives in hand and is not built here.
