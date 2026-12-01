#!/usr/bin/env python3
"""Backup for the Jeeves appliance: snapshot, prove, restore.

The record is small — the Chroma lake is about 2 MB and the state in
~/.jeeves is a few kilobytes — which decides the snapshot method. Chroma keeps
its metadata in sqlite and its vectors in per-segment files, and a copy that
catches one of them ahead of the other restores to an index that answers
wrongly instead of failing. No count check detects that reliably, so the copy
is taken with jeeves-web stopped: a couple of seconds of downtime at 03:45
buys the removal of the whole failure class. `--no-quiesce` exists for tests
and for a run by hand with the service already down.

  snapshot   stage the artifacts, encrypt, checksum, prune, write status
  verify     decrypt an archive into a scratch dir and prove it holds a lake
             that opens, holds the counts it held, and can be queried
  restore    decrypt an archive into a directory; never over live data unless
             told twice
  selftest   run the whole cycle in a temp dir against a synthetic lake, then
             damage the archive and confirm the checks fail

The passphrase is in a key file outside the repository (default
/etc/jeeves-backup.key, mode 600) and is inside no archive. A key stored
beside its own ciphertext protects nothing.

Nothing here prints the key or the archive contents.
"""
import argparse
import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_DIR = os.getenv("JEEVES_BACKUP_DIR", "/mnt/jeeves-backup")
KEY_FILE = os.getenv("JEEVES_BACKUP_KEY", "/etc/jeeves-backup.key")
MANIFEST = os.getenv("JEEVES_BACKUP_MANIFEST", os.path.join(REPO, "backup", "artifacts.txt"))
STATUS = os.getenv("JEEVES_BACKUP_STATUS", os.path.expanduser("~/.jeeves/backup-status.json"))
LOG = os.getenv("JEEVES_BACKUP_LOG", "/var/log/jeeves-backup.log")
KEEP = int(os.getenv("JEEVES_BACKUP_KEEP", "30"))
SERVICE = os.getenv("JEEVES_SERVICE", "jeeves-web.service")
QUIESCE = os.getenv("JEEVES_BACKUP_QUIESCE", "systemd")
PREFIX = "jeeves"
LIVE_PATHS = ("/mnt/lake/index", os.path.expanduser("~/.jeeves"))


class BackupError(Exception):
    """Anything that makes the run a failure rather than a surprise."""


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def log(message):
    line = "%s %s" % (now(), message)
    print(line, flush=True)
    try:
        with open(LOG, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass  # a log that cannot be written must not fail the backup


def status_path():
    """Where the status file goes: the state directory the manifest names.

    The unit runs as root, so `~` is root's home and a status file written
    there is invisible to the web app and to its owner. The path comes from the
    manifest instead — the artifact owned `state` — which is the same directory
    the Settings page reads, with an environment override for tests.
    """
    override = os.getenv("JEEVES_BACKUP_STATUS")
    if override:
        return override
    try:
        for kind, owner, target, _ in parse_manifest(MANIFEST):
            if kind == "DIR" and owner == "state":
                return os.path.join(target, "backup-status.json")
    except (OSError, BackupError):
        pass
    return STATUS


def write_status(state, **fields):
    """Merge-write the status file the Settings page reads. Returns success.

    Ownership follows the containing directory rather than the caller: root
    writes the file, jeeves must read it, and a root-owned 600 file is a
    failure that looks exactly like no backup having run.
    """
    try:
        path = status_path()
        directory = os.path.dirname(path)
        os.makedirs(directory, exist_ok=True)
        current = {}
        try:
            with open(path) as f:
                current = json.load(f)
        except (OSError, ValueError):
            current = {}
        current.update({k: v for k, v in fields.items() if v is not None})
        current["state"] = state
        current["state_at"] = now()
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(current, f, indent=2, sort_keys=True)
        os.chmod(tmp, 0o600)
        if os.geteuid() == 0:
            owner = os.stat(directory)
            os.chown(tmp, owner.st_uid, owner.st_gid)
        os.replace(tmp, path)
        return True
    except OSError as exc:
        log("FAIL  could not write %s: %s" % (status_path(), exc))
        return False


def run(cmd, **kwargs):
    """Run a command, and on failure report its own words rather than a code."""
    try:
        return subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs)
    except FileNotFoundError:
        raise BackupError("%s is not installed" % cmd[0])
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip().splitlines()
        raise BackupError("%s failed: %s" % (" ".join(cmd[:3]), detail[-1] if detail else exc.returncode))


# ---------------------------------------------------------------- manifest

def parse_manifest(path):
    """TYPE:OWNER:PATH[:EXCLUDE], one per line. Comments and blanks ignored."""
    items = []
    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(":", 3)
            if len(parts) < 3:
                raise BackupError("manifest line has fewer than three fields: %r" % line)
            kind, owner, target = parts[0].strip().upper(), parts[1].strip(), parts[2].strip()
            excludes = [x.strip() for x in parts[3].split(",")] if len(parts) > 3 and parts[3].strip() else []
            if kind not in ("DIR", "FILE", "SQLITE"):
                raise BackupError("unknown artifact type %r in %r" % (kind, line))
            items.append((kind, owner, target, excludes))
    if not items:
        raise BackupError("manifest %s is empty" % path)
    return items


def copy_artifact(kind, owner, target, excludes, stage, missing):
    dest_dir = os.path.join(stage, owner)
    name = os.path.basename(target.rstrip("/"))
    dest = os.path.join(dest_dir, name)
    if not os.path.exists(target):
        log("WARN  missing %s:%s" % (kind, target))
        missing.append(target)
        return None
    os.makedirs(dest_dir, exist_ok=True)
    if kind == "DIR":
        def ignore(directory, names):
            return [n for n in names if n in excludes]
        shutil.copytree(target, dest, symlinks=False, ignore=ignore)
        log("OK    dir    %s/%s (%d files)" % (owner, name, sum(len(f) for _, _, f in os.walk(dest))))
    elif kind == "FILE":
        shutil.copy2(target, dest)
        log("OK    file   %s/%s" % (owner, name))
    else:
        source = sqlite3.connect(target)
        sink = sqlite3.connect(dest)
        try:
            source.backup(sink)
        finally:
            sink.close()
            source.close()
        log("OK    sqlite %s/%s" % (owner, name))
    return "%s/%s" % (owner, name)


# ---------------------------------------------------------------- the lake

def lake_counts(lake_dir):
    """Collections, their sizes and their dimensions, read from sqlite alone.

    Read-only on purpose: the live lake is owned by the running service, and a
    verification step that opens it with a Chroma client can write to it.
    """
    db = os.path.join(lake_dir, "chroma.sqlite3")
    if not os.path.isfile(db):
        raise BackupError("no chroma.sqlite3 under %s" % lake_dir)
    uri = "file:%s?mode=ro" % db
    con = sqlite3.connect(uri, uri=True)
    try:
        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise BackupError("sqlite integrity check on %s said %r" % (db, integrity))
        rows = con.execute("SELECT id, name, dimension FROM collections ORDER BY name").fetchall()
        found = {}
        for cid, name, dimension in rows:
            count = con.execute(
                "SELECT COUNT(*) FROM embeddings e JOIN segments s ON e.segment_id = s.id "
                "WHERE s.collection = ?", (cid,)
            ).fetchone()[0]
            if not dimension:
                blob = con.execute(
                    "SELECT e.embedding FROM embeddings e JOIN segments s ON e.segment_id = s.id "
                    "WHERE s.collection = ? AND e.embedding IS NOT NULL LIMIT 1", (cid,)
                ).fetchone()
                dimension = (len(blob[0]) // 4) if blob and blob[0] else 0
            found[name] = {"count": count, "dimension": dimension}
        return {"integrity": integrity, "collections": found}
    finally:
        con.close()


def check_lake(lake_dir, expected):
    """Prove a restored lake opens, holds the recorded counts, and answers.

    The query supplies its own vector, so the embedding model is never loaded:
    this runs in about two seconds and does not need two gigabytes of RAM
    alongside the language model.
    """
    import chromadb

    found = lake_counts(lake_dir)["collections"]
    if set(found) != set(expected):
        raise BackupError("collections differ: archive has %s, restored lake has %s"
                          % (sorted(expected), sorted(found)))
    client = chromadb.PersistentClient(path=lake_dir)
    for collection in client.list_collections():
        want = expected[collection.name]
        got = collection.count()
        if got != want["count"]:
            raise BackupError("%s: archive says %d records, restored lake has %d"
                              % (collection.name, want["count"], got))
        dimension = want.get("dimension") or 0
        if dimension and want["count"]:
            probe = collection.query(query_embeddings=[[0.01] * dimension],
                                     n_results=min(3, want["count"]))
            hits = len(probe["ids"][0]) if probe.get("ids") else 0
            if not hits:
                raise BackupError("%s: index loaded but answered nothing" % collection.name)
            log("OK    lake   %s: %d records, %d-d vector search returns %d"
                % (collection.name, got, dimension, hits))
        else:
            log("OK    lake   %s: %d records (empty index)" % (collection.name, got))


def check_state(state_dir):
    """State files must parse. A truncated transcript is a silent data loss."""
    checked = 0
    for name in sorted(os.listdir(state_dir)):
        path = os.path.join(state_dir, name)
        if not os.path.isfile(path):
            continue
        checked += 1
        if name.endswith(".json"):
            with open(path) as f:
                json.load(f)
        elif name.endswith(".jsonl"):
            with open(path) as f:
                for number, line in enumerate(f, 1):
                    if line.strip():
                        json.loads(line)
        elif os.path.getsize(path) == 0 and name.endswith(".md"):
            raise BackupError("%s is empty" % name)
    log("OK    state  %d files parse" % checked)


# ---------------------------------------------------------------- quiesce

def _service_state():
    result = subprocess.run(["systemctl", "is-active", SERVICE], capture_output=True, text=True)
    return result.stdout.strip()


def _await_service(want, seconds=45):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if _service_state() == want:
            return True
        time.sleep(0.5)
    return False


def quiesce_stop():
    if QUIESCE != "systemd":
        log("OK    quiesce skipped (JEEVES_BACKUP_QUIESCE=%s)" % QUIESCE)
        return False
    if os.geteuid() != 0:
        raise BackupError("stopping %s needs root; run under systemd or as root" % SERVICE)
    was_active = _service_state() == "active"
    if not was_active:
        log("NOTE  %s was already down; snapshot will be taken as it stands" % SERVICE)
        return False
    run(["systemctl", "stop", SERVICE])
    if not _await_service("inactive", 30):
        raise BackupError("%s did not stop within 30 s" % SERVICE)
    log("OK    stopped %s for the snapshot" % SERVICE)
    return True


def quiesce_start(stopped, failure=None):
    """Always bring the appliance back. A backup that leaves it down is worse
    than a backup that did not run."""
    if not stopped:
        return
    try:
        run(["systemctl", "start", SERVICE])
    except BackupError as exc:
        raise BackupError("%s did not restart: %s%s"
                          % (SERVICE, exc, " (earlier failure: %s)" % failure if failure else ""))
    if not _await_service("active", 45):
        raise BackupError("%s did not come back to active within 45 s" % SERVICE)
    log("OK    restarted %s" % SERVICE)


# ---------------------------------------------------------------- archive

def newest_archive(directory):
    names = [n for n in os.listdir(directory) if n.startswith(PREFIX + "-") and n.endswith(".tar.gz.enc")]
    if not names:
        raise BackupError("no %s-*.tar.gz.enc in %s" % (PREFIX, directory))
    return os.path.join(directory, sorted(names)[-1])


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def encrypt(tar_path, out_path):
    run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-salt", "-md", "sha256",
         "-in", tar_path, "-out", out_path, "-pass", "file:%s" % KEY_FILE])


def decrypt(archive, out_path):
    run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256",
         "-in", archive, "-out", out_path, "-pass", "file:%s" % KEY_FILE])


def check_stream(tar_path):
    """Read the gzip stream to its end, which is where its CRC and length live.

    Without this, a damaged archive can hand tar a member list that simply
    stops early and looks like a short but valid backup. The failure must be
    the archive, named as such, not a missing file three steps later.
    """
    import gzip
    total = 0
    try:
        with gzip.open(tar_path, "rb") as stream:
            for block in iter(lambda: stream.read(1 << 20), b""):
                total += len(block)
    except (OSError, EOFError) as exc:
        raise BackupError("compressed stream is damaged after %d bytes: %s" % (total, exc))
    return total


def preflight(need_manifest=True):
    if not os.path.isfile(KEY_FILE):
        raise BackupError("no key file at %s (chmod 600, outside the repository)" % KEY_FILE)
    mode = os.stat(KEY_FILE).st_mode & 0o777
    if mode & 0o077:
        raise BackupError("key file %s is mode %o; it must not be readable by others" % (KEY_FILE, mode))
    if need_manifest and not os.path.isfile(MANIFEST):
        raise BackupError("no manifest at %s" % MANIFEST)
    for tool in ("openssl", "tar"):
        if not shutil.which(tool):
            raise BackupError("%s is not installed" % tool)


# ---------------------------------------------------------------- commands

def cmd_snapshot(args):
    preflight()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    free = shutil.disk_usage(BACKUP_DIR).free
    if free < 200 * 1024 * 1024:
        raise BackupError("%s has only %d MB free" % (BACKUP_DIR, free // (1024 * 1024)))

    items = parse_manifest(MANIFEST)
    stage = tempfile.mkdtemp(prefix="jeeves-backup-stage-")
    tar_tmp = os.path.join(stage, "..", "jeeves-backup-%d.tar.gz" % os.getpid())
    tar_tmp = os.path.abspath(tar_tmp)
    stopped = False
    failure = None
    try:
        missing = []
        log("START snapshot of %d artifacts" % len(items))
        stopped = quiesce_stop()
        lake_member = None
        members = {}
        for kind, owner, target, excludes in items:
            member = copy_artifact(kind, owner, target, excludes, stage, missing)
            if member:
                members[owner] = member
            if owner == "lake" and kind == "DIR" and member:
                lake_member = member

        counts = None
        if lake_member:
            counts = lake_counts(os.path.join(stage, lake_member))
            log("OK    index  %d collections, %d records"
                % (len(counts["collections"]), sum(c["count"] for c in counts["collections"].values())))

        with open(os.path.join(stage, "VERSIONS.txt"), "w") as f:
            f.write("created=%s\n" % now())
            f.write("host=%s\n" % socket.gethostname())
            head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"],
                                  capture_output=True, text=True)
            f.write("jeeves=%s\n" % (head.stdout.strip() if head.returncode == 0 else "unknown"))
        with open(os.path.join(stage, "INDEX.json"), "w") as f:
            json.dump({"created": now(), "lake_member": lake_member, "members": members,
                       "lake": counts}, f, indent=2)

        if counts is None:
            raise BackupError("manifest names no lake DIR; refusing a backup with no lake in it")

        try:
            quiesce_start(stopped)
            stopped = False
        except BackupError as exc:
            failure = str(exc)
            raise

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        out = os.path.join(BACKUP_DIR, "%s-%s.tar.gz.enc" % (PREFIX, stamp))
        run(["tar", "-czf", tar_tmp, "-C", stage, "."])
        encrypt(tar_tmp, out)
        checksum = sha256_of(out)
        with open(out + ".sha256", "w") as f:
            f.write("%s  %s\n" % (checksum, os.path.basename(out)))

        archives = sorted(n for n in os.listdir(BACKUP_DIR)
                          if n.startswith(PREFIX + "-") and n.endswith(".tar.gz.enc"))
        for stale in archives[:-KEEP] if len(archives) > KEEP else []:
            for suffix in ("", ".sha256"):
                try:
                    os.remove(os.path.join(BACKUP_DIR, stale + suffix))
                except OSError:
                    pass
            log("PRUNE removed %s" % stale)

        size = os.path.getsize(out)
        log("DONE  wrote %s (%d KB, %d collections, %d records)"
            % (os.path.basename(out), size // 1024, len(counts["collections"]),
               sum(c["count"] for c in counts["collections"].values())))
        recorded = write_status("snapshot", last_attempt=now(), last_success=now(),
                                archive=os.path.basename(out), bytes=size, sha256=checksum,
                                retained=len(archives), error="", missing=len(missing),
                                collections=counts["collections"])
        if not recorded:
            log("FAIL  the archive was written but its status could not be recorded, so nothing")
            log("      would report a failure next time. Counted as a failure.")
            return 1
        if missing:
            log("FAIL  %d artifact(s) missing; the archive is incomplete" % len(missing))
            write_status("failed", last_attempt=now(), error="missing: " + ", ".join(missing))
            return 2
        return 0
    except (BackupError, OSError) as exc:
        log("FAIL  %s" % exc)
        write_status("failed", last_attempt=now(), error=str(exc))
        try:
            quiesce_start(stopped, str(exc))
        except BackupError as exc2:
            log("FAIL  %s" % exc2)
            write_status("failed", last_attempt=now(), error="%s; %s" % (exc, exc2))
        return 1
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        if os.path.exists(tar_tmp):
            os.remove(tar_tmp)


def cmd_verify(args):
    preflight(need_manifest=False)
    archive = args.archive or newest_archive(BACKUP_DIR)
    if not os.path.isfile(archive):
        raise BackupError("no such archive: %s" % archive)
    name = os.path.basename(archive)

    if os.path.isfile(archive + ".sha256"):
        with open(archive + ".sha256") as f:
            want = f.read().split()[0]
        got = sha256_of(archive)
        if want != got:
            raise BackupError("%s checksum is %s, archive is %s" % (name, want[:12], got[:12]))
        log("OK    checksum matches")
    else:
        log("WARN  no .sha256 beside %s; integrity not checked" % name)

    work = tempfile.mkdtemp(prefix="jeeves-backup-verify-")
    tar_path = os.path.join(work, "archive.tar.gz")
    root = os.path.join(work, "restored")
    try:
        decrypt(archive, tar_path)
        log("OK    decrypted with %s" % KEY_FILE)
        size = check_stream(tar_path)
        log("OK    stream intact (%d KB uncompressed)" % (size // 1024))
        os.makedirs(root)
        with tarfile.open(tar_path) as tf:
            count = 0
            for member in tf:
                tf.extract(member, root)
                count += 1
        log("OK    unpacked %d members" % count)

        with open(os.path.join(root, "INDEX.json")) as f:
            index = json.load(f)
        member = index.get("lake_member")
        if not member:
            raise BackupError("archive carries no lake_member in INDEX.json")
        lake = os.path.join(root, member)
        check_lake(lake, index["lake"]["collections"])
        state_member = (index.get("members") or {}).get("state")
        if state_member:
            check_state(os.path.join(root, state_member))
        else:
            log("WARN  archive carries no state directory")

        log("DONE  %s is restorable (%d collections, %d records)"
            % (name, len(index["lake"]["collections"]),
               sum(c["count"] for c in index["lake"]["collections"].values())))
        if not write_status("snapshot", last_verified=now(), verified_archive=name, verify_error=""):
            log("FAIL  the archive verified but the result could not be recorded")
            return 1
        return 0
    except (BackupError, OSError, KeyError, ValueError) as exc:
        log("FAIL  %s is not restorable: %s" % (name, exc))
        write_status("failed", last_verified=now(), verified_archive=name, verify_error=str(exc),
                     error="verify failed: %s" % exc)
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


def cmd_restore(args):
    preflight(need_manifest=False)
    archive = args.archive or newest_archive(BACKUP_DIR)
    target = os.path.abspath(os.path.expanduser(args.to))
    if target in LIVE_PATHS and not args.force:
        raise BackupError("%s is live data; stop jeeves-web and pass --force if that is really what you want" % target)
    if os.path.isdir(target) and os.listdir(target) and not args.force:
        raise BackupError("%s is not empty; pass --force to write into it anyway" % target)

    work = tempfile.mkdtemp(prefix="jeeves-backup-restore-")
    tar_path = os.path.join(work, "archive.tar.gz")
    try:
        decrypt(archive, tar_path)
        os.makedirs(target, exist_ok=True)
        with tarfile.open(tar_path) as tf:
            tf.extractall(target)
        log("DONE  restored %s into %s" % (os.path.basename(archive), target))
        for entry in sorted(os.listdir(target)):
            log("      %s" % entry)
        log("NOTE  the lake belongs at /mnt/lake/index and the state at ~/.jeeves;")
        log("      move them yourself, with jeeves-web stopped, then verify by use.")
        return 0
    except (BackupError, OSError) as exc:
        log("FAIL  restore failed: %s" % exc)
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _synthetic_lake(path):
    """A tiny lake with vectors supplied directly, so no model is loaded."""
    import chromadb
    os.makedirs(path, exist_ok=True)
    client = chromadb.PersistentClient(path=path)
    for name, count in (("selftest_lake", 12), ("selftest_memory", 5)):
        collection = client.create_collection(name=name)
        collection.add(
            ids=["%s-%d" % (name, i) for i in range(count)],
            embeddings=[[round((i + 1) / 100.0, 4)] * 8 for i in range(count)],
            documents=["%s record %d" % (name, i) for i in range(count)],
            metadatas=[{"i": i} for i in range(count)],
        )
    del client


def cmd_selftest(args):
    """Prove the cycle, and prove the guards bite, without touching live data."""
    global BACKUP_DIR, KEY_FILE, MANIFEST, LOG, QUIESCE, KEEP
    saved = (BACKUP_DIR, KEY_FILE, MANIFEST, LOG, QUIESCE, KEEP,
             os.environ.get("JEEVES_BACKUP_STATUS"))
    workspace = tempfile.mkdtemp(prefix="jeeves-backup-selftest-")
    try:
        BACKUP_DIR = os.path.join(workspace, "archives")
        KEY_FILE = os.path.join(workspace, "key")
        MANIFEST = os.path.join(workspace, "artifacts.txt")
        os.environ["JEEVES_BACKUP_STATUS"] = os.path.join(workspace, "status.json")
        LOG = os.path.join(workspace, "log")
        QUIESCE = "none"
        os.makedirs(BACKUP_DIR)

        with open(KEY_FILE, "w") as f:
            f.write("selftest-only-not-a-real-key\n")
        os.chmod(KEY_FILE, 0o600)

        source = os.path.join(workspace, "source")
        lake = os.path.join(source, "index")
        state = os.path.join(source, "state")
        _synthetic_lake(lake)
        os.makedirs(os.path.join(state, "voices"))
        with open(os.path.join(state, "settings.json"), "w") as f:
            json.dump({"self_name": "Jeeves"}, f)
        with open(os.path.join(state, "health-rules.md"), "w") as f:
            f.write("- nothing\n")
        with open(os.path.join(state, "transcript.jsonl"), "w") as f:
            f.write('{"role": "user"}\n{"role": "assistant"}\n')
        with open(os.path.join(state, "voices", "model.onnx"), "wb") as f:
            f.write(b"x" * 1024)
        with open(MANIFEST, "w") as f:
            f.write("DIR:lake:%s\nDIR:state:%s:voices\n" % (lake, state))

        def step(label, code):
            if code != 0:
                raise BackupError("%s returned %d" % (label, code))
            print("PASS  %s" % label, flush=True)

        step("snapshot", cmd_snapshot(argparse.Namespace()))
        status_file = os.environ["JEEVES_BACKUP_STATUS"]
        if not os.path.isfile(status_file):
            raise BackupError("no status file was written to %s" % status_file)
        with open(status_file) as f:
            recorded = json.load(f)
        if recorded.get("state") != "snapshot" or not recorded.get("last_success"):
            raise BackupError("status file does not record a successful snapshot: %r" % recorded)
        print("PASS  status file records the run", flush=True)

        # Without the override the path must come from the manifest: under
        # systemd HOME is root's, and a status file written there is invisible.
        os.environ.pop("JEEVES_BACKUP_STATUS", None)
        derived = status_path()
        os.environ["JEEVES_BACKUP_STATUS"] = status_file
        if derived != os.path.join(state, "backup-status.json"):
            raise BackupError("status path is %r, not the manifest state directory %r" % (derived, state))
        print("PASS  status path derives from the manifest, not from HOME", flush=True)
        archives = [n for n in os.listdir(BACKUP_DIR) if n.endswith(".tar.gz.enc")]
        if len(archives) != 1:
            raise BackupError("expected one archive, found %d" % len(archives))
        step("verify the new archive", cmd_verify(argparse.Namespace(archive=None)))

        # The exclusions must actually exclude.
        work = tempfile.mkdtemp(prefix="jeeves-backup-check-")
        try:
            decrypt(os.path.join(BACKUP_DIR, archives[0]), os.path.join(work, "a.tar.gz"))
            with tarfile.open(os.path.join(work, "a.tar.gz")) as tf:
                names = tf.getnames()
            if any("voices" in n for n in names):
                raise BackupError("voices/ was excluded from the manifest and is in the archive")
            if not any(n.endswith("settings.json") for n in names):
                raise BackupError("state files are missing from the archive")
            print("PASS  exclusions honoured, state present", flush=True)
        finally:
            shutil.rmtree(work, ignore_errors=True)

        damaged = os.path.join(workspace, "damaged.tar.gz.enc")
        shutil.copy2(os.path.join(BACKUP_DIR, archives[0]), damaged)
        with open(damaged, "r+b") as f:
            f.seek(-2048, os.SEEK_END)
            block = f.read(1)
            f.seek(-2048, os.SEEK_END)
            f.write(bytes([block[0] ^ 0xFF]))
        if cmd_verify(argparse.Namespace(archive=damaged)) == 0:
            raise BackupError("a damaged archive verified as restorable; the check does not bite")
        print("PASS  a damaged archive is refused", flush=True)

        truncated = os.path.join(workspace, "truncated.tar.gz.enc")
        size = os.path.getsize(os.path.join(BACKUP_DIR, archives[0]))
        with open(os.path.join(BACKUP_DIR, archives[0]), "rb") as src, open(truncated, "wb") as dst:
            dst.write(src.read(size // 2))
        if cmd_verify(argparse.Namespace(archive=truncated)) == 0:
            raise BackupError("a truncated archive verified as restorable")
        print("PASS  a truncated archive is refused", flush=True)

        restore_to = os.path.join(workspace, "restored")
        if cmd_restore(argparse.Namespace(archive=None, to=restore_to, force=False)) != 0:
            raise BackupError("restore into an empty directory failed")
        check_lake(os.path.join(restore_to, "lake", "index"), lake_counts(lake)["collections"])
        print("PASS  restored lake opens and matches the source", flush=True)

        # Retention last, because it deletes archives: three more runs with
        # KEEP=2 must leave two archives and exactly two checksums. Pruning has
        # never run anywhere it could be seen doing nothing, or too much.
        KEEP = 2
        for _ in range(3):
            time.sleep(1)
            step("snapshot for retention", cmd_snapshot(argparse.Namespace()))
        archives_left = sorted(n for n in os.listdir(BACKUP_DIR) if n.endswith(".tar.gz.enc"))
        sums_left = sorted(n for n in os.listdir(BACKUP_DIR) if n.endswith(".sha256"))
        if len(archives_left) != KEEP:
            raise BackupError("retention kept %d archives with KEEP=%d: %s"
                              % (len(archives_left), KEEP, archives_left))
        if len(sums_left) != KEEP:
            raise BackupError("retention left %d checksums for %d archives"
                              % (len(sums_left), len(archives_left)))
        orphan = [n for n in sums_left if n[:-len(".sha256")] not in archives_left]
        if orphan:
            raise BackupError("checksums orphaned by pruning: %s" % orphan)
        print("PASS  retention prunes to KEEP, checksums with it, no orphans", flush=True)

        print("SELFTEST OK", flush=True)
        return 0
    except (BackupError, OSError) as exc:
        print("SELFTEST FAIL  %s" % exc, flush=True)
        return 1
    finally:
        BACKUP_DIR, KEY_FILE, MANIFEST, LOG, QUIESCE, KEEP = saved[:6]
        if saved[6] is None:
            os.environ.pop("JEEVES_BACKUP_STATUS", None)
        else:
            os.environ["JEEVES_BACKUP_STATUS"] = saved[6]
        shutil.rmtree(workspace, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Jeeves backup: snapshot, verify, restore.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("snapshot", help="take a snapshot, encrypt it, prune old ones")

    verify = sub.add_parser("verify", help="prove an archive restores")
    verify.add_argument("--archive", help="archive to check; default newest")

    restore = sub.add_parser("restore", help="unpack an archive into a directory")
    restore.add_argument("--archive", help="archive to unpack; default newest")
    restore.add_argument("--to", required=True, help="directory to write the contents into")
    restore.add_argument("--force", action="store_true", help="allow a live or non-empty target")

    sub.add_parser("selftest", help="full cycle plus damaged-archive checks, in a temp dir")

    args = parser.parse_args(argv)
    handlers = {"snapshot": cmd_snapshot, "verify": cmd_verify,
                "restore": cmd_restore, "selftest": cmd_selftest}
    try:
        return handlers[args.command](args)
    except BackupError as exc:
        log("FAIL  %s" % exc)
        write_status("failed", last_attempt=now(), error=str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
