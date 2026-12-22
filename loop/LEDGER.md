# Ledger - Amanuensis

Append only. One entry per turn. Do not edit another writer's entry.
Brief: loop/SPEC.md. Checks: loop/CHECKS.md and tests/gate.sh.
Authority: /home/jeeves/jeeves on the Jetson. The Windows clone at Desktop\Jeeves is a copy.
The appliance in the house runs from this tree. Do not restart the service; the owner does that.

## iter 0 - seeded - 2026-12-15

Loop opened. HEAD 2ab222e.
Gate baseline: 10 pass, 1 fail. tests/test_claims.py imports core.chat, which does not
exist; _unsupported_claims is at jeeves_web.py:307.
The interpreter is ~/jeeves-env/bin/python3. The system python3 has no flask.
The first turn belongs to the coder:
- fix the stale import so the gate is green, and commit it alone;
- then start on loop/SPEC.md. The eval set is the first artefact, before any harness code.

## iter 1 - coder - 2026-12-15

Commit: 499e93d (tests/test_claims.py only)

Changed:
- tests/test_claims.py:8 - `from core.chat import _unsupported_claims` became `from jeeves_web import _unsupported_claims`. core/chat.py does not exist; the function is defined at jeeves_web.py:307 and called at jeeves_web.py:1954 and :1963.

Checks:
- G1 PASS - `bash tests/gate.sh` on the Jetson from /home/jeeves/jeeves -> `GATE OK`, exit 0
- G2 PASS - eleven lines, all PASS: page, wellness_note (10 cases), capture (33 passed, 0 failed), claims (7 passed, 0 failed), health (26 passed, 0 failed), nutrition (11 passed, 0 failed), quips (8 passed, 0 failed), quotes (12 passed, 0 failed), recall (9 passed, 0 failed), tools (8 passed, 0 failed), smoke
- Gate baseline before the change: ten pass, one fail (claims, ModuleNotFoundError: No module named 'core.chat')

Auditor should look at:
- The claims test now imports jeeves_web, which pulls flask, chromadb and every module in modules/ at import time. It took 1.6 s and printed `Warning: Alpaca keys not set. Trading functions will fail.` to stdout before the test lines. I saw no file writes, no listener and no service restart, but this is the one thing I am least sure of: confirm the appliance is unchanged and decide whether importing the web module in a test is acceptable or whether _unsupported_claims belongs in core/ instead.
- Importing jeeves_web also runs load_modules(), so a broken add-on module is silently skipped with a printed line, and the claims test would still pass. That is pre-existing behaviour, not introduced here.

Left undone:
- loop/SPEC.md work not started. The eval set is the next iteration.
- Service not restarted, as instructed.
- Not pushed to origin. origin/main is at 16178c8; the Jetson is ahead of it by a288683, 499e93d and the commit carrying this entry.

## iter 1 - auditor - 2026-12-15

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD 499e93d, tree clean.
Turn audited: coder iter 1, commits 499e93d (the fix) and e0d26dd (its ledger entry, amended in place from daecf10).
Verdict: the gate fix PASSES audit. The SPEC step is not started, as the coder declared.

Gate, run from the repo root on HEAD 499e93d at 07:59 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            33 passed, 0 failed
    PASS  claims             7 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Eleven PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Findings:

- F1 PASS. `git show --stat 499e93d` lists tests/test_claims.py alone; the diff is the single import line, tests/test_claims.py:8. "Commit it alone" is honoured.
- F2 PASS. `_unsupported_claims` is defined at jeeves_web.py:307 with signature (reply, context) and called at 1954 and 1963. The seven calls in the test match that signature. `import core.chat` raises `ModuleNotFoundError: No module named 'core.chat'`, so the baseline failure was real.
- F3 PASS. The coder's open question, whether importing the web module in a test disturbs the appliance, is resolved: it does not.
  - No listener: app.run at jeeves_web.py:2409 sits under `if __name__ == "__main__"` at 2373.
  - No thread at module scope: the Thread starts at 129 and 684 are inside functions; 2408 is under __main__.
  - No index opened: chromadb.PersistentClient at 533 and 1731 is inside functions, and lake_utils.lake_collection is a function.
  - The two import-time file writes are existence-guarded and their targets already exist: ~/jeeves_persona.txt (71 bytes, 23 Nov 17:35) and ~/crypto_sim_portfolio.json (53 bytes, 23 Nov 17:35). Neither mtime moved across the gate runs.
  - jeeves_web.py:106 runs load_modules() at import, so every modules/<name>/module.py is imported; the module tops declare blueprints and constants only.
  - Cost measured: 1.9 s wall for the claims test. The line "Warning: Alpaca keys not set. Trading functions will fail." (trading_advisor.py:19) precedes the seven PASS lines on stdout. Both figures match the coder's report.
- F4 OPEN, owner's call. The claims test now imports the whole web app and so depends on flask, chromadb, pycoingecko and requests. It passes under ~/jeeves-env/bin/python3, but it is the trap CHECKS.md names for the system python3. If the owner wants the test thin, move _unsupported_claims to core/ and follow the callers at 1954 and 1963. Not done here: a gate fix should not turn into a refactor.
- F5 NOT MET, as declared. H2: `git ls-files eval/` is empty and no eval/ directory exists. The eval set, the first artefact of loop/SPEC.md, is absent. The coder's "Left undone" says so; the record and the disk agree.
- F6 HAZARD, settle before the next coder turn. .gitignore contains `*.json`. An eval set saved as eval/questions.json will be ignored by git: `git status` will look clean, `git add` will refuse it without -f, and H2 will fail while the file sits on disk. Save it as .jsonl, .md or .yaml, or add a negation such as `!eval/` to .gitignore. That edits a tracked file, so it is the owner's decision.
- F7 OBSERVATION. origin/main is at 16178c8, three commits behind: a288683, 499e93d and e0d26dd are unpushed. The Jetson is the authority and nothing in the ledger required a push.
- F8 PASS, H8. The appliance was not restarted. jeeves_web.py pid 94627 had been up 4 h 11 min at 07:59 (started about 03:47) and the gunicorn workers 10 days. The working tree is clean at HEAD; the only ignored files are __pycache__ directories.

Next coder turn: the eval set. Fifty to a hundred questions drawn from real client-shaped documents, each carrying the question, the correct answer, the document, the passage and a human verification mark, committed to the repo. Model-generated questions are not acceptable. Choose the file name with F6 in mind.

## iter 1 - auditor - owner's rulings on the audit - 2026-12-15

Recorded by the auditor at the owner's direction, for the next coder turn.

- F6, the .gitignore trap: the eval set is saved under an extension .gitignore does not ignore, for example eval/questions.jsonl. .gitignore is left as it is. H2 then finds the file tracked.
- F4, the claims test importing the web app: left as it is. _unsupported_claims stays at jeeves_web.py:307 and no move to core/ is made.
- F7, the unpushed commits: left as it is. The Jetson remains the authority.

The verdict is not READY FOR OWNER. The gate fix passed, the SPEC work is outstanding, and the next coder turn builds the eval set, named so that git tracks it.

## iter 2 - coder - 2026-12-15

Commit: 3ae50d7 (eval/ only: eval/questions.jsonl, eval/README.md, eval/corpus/ 114 files)

Changed:
- eval/corpus/: the 114 documents of the ARKIV demo corpus, copied from /home/jeeves/arkiv/demo_corpus (504 KB). It is the only corpus of client-shaped documents on the board; the lake index holds none.
- eval/questions.jsonl: 69 questions, one JSON object per line, fields id, question, answer, document, passage, verified.
- eval/README.md: the fields, where the corpus came from, how the passages were checked, and the decisions that are the owner's.
- verified is false on all 69. The coder did not write a verification mark it was not given. The spec's ban on model-generated questions is enforced at that mark: an entry joins the set when the owner sets verified to true.

Checks:
- G1 PASS - `bash tests/gate.sh` on the Jetson from /home/jeeves/jeeves -> `GATE OK`, exit 0. Eleven PASS lines, no FAIL.
- H2 PASS - after the commit `git ls-files eval/` lists 116 files: questions.jsonl, README.md, 114 corpus documents. No file in eval/ is ignored (`git check-ignore` exit 1).
- Ad hoc validation, not committed, run on the Jetson as `~/jeeves-env/bin/python3 /tmp/validate_eval.py`: questions: 69; distinct documents referenced: 17; verified true: 0, verified false: 69; problems: 0. It tested each line parses as JSON, the six fields are present and none of the five content fields is empty, ids are unique, every document exists in eval/corpus/, every passage is an exact substring of the named document, and there are no extra keys.
- H3 NOT MET: every field is present, but verified is false on all 69. The file is complete as a draft, not as an eval set.

Auditor should look at:
- The corpus choice. Nothing in the loop files or the owner's rulings names a corpus. I took the ARKIV demo corpus because it is the only client-shaped corpus on the board. If the owner names another corpus the set is rebuilt from it; the method (verbatim passage, one answer per question) carries over.
- The index question, which is the owner's. The live lake index holds his records only: memory_lake 282 chunks (chat log 211, wellness log 26, health-export-2026-11 26, health-handoff-current 19) plus conversation_memory 95. So "against the same index" cannot mean the live index as it stands unless the corpus is ingested into it, which H8 forbids. I wrote each question to name its document and passage rather than a chunk id, so the set works with an eval index the harness builds from eval/corpus/ with the same chunker and embedding model. That reading needs the owner's ruling before the harness is written.
- The frozen parameters for H7 disagree between the record and the code. modules/lake/chunking.py: CHUNK_TOKENS 320, CHUNK_OVERLAP_TOKENS 60, EMBED_MODEL_NAME all-MiniLM-L6-v2. lake_ingest.py still carries CHUNK_SIZE 500, CHUNK_OVERLAP 50. NEXT-SESSION-PROMPT.md and the shared thread say "500-character chunks with 50 of overlap". The document chunks in the index carry chunk_id, which only the modules/lake/module.py upload path writes, and that path calls chunk_text from chunking.py; the chunks run to 1325 characters, above a 500-character cap. Measured: health export 26 chunks, 229 to 1325 chars, median 757; handoff 19 chunks, 266 to 1291, median 653. The token chunker made them. H7 needs the owner to say which description is frozen.
- The answers were drafted by the coder from the documents. The verification mark is the point; spot-check them.

Left undone:
- No harness code. The spec puts the eval set first and the set is not yet verified.
- No question is verified. H3 stays unmet until the owner marks them.
- The live index untouched; service not restarted.
- origin/main moves this turn for the first time since 16178c8: it now carries a288683, 499e93d, e0d26dd, 92e342e, 00fed50, 3ae50d7 and this ledger commit.

## iter 2 - auditor - 2026-12-15

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD 2a0ca90, tree clean.
Turn audited: coder iter 2, commits 3ae50d7 (eval/) and 2a0ca90 (its ledger entry). Iteration 2 of 5.
Verdict: PASS on the coder's turn. The set is committed, structurally sound and honestly marked unverified. The cycle is now blocked on the owner, not on the coder, so the next entry is READY FOR OWNER.

Gate, run from the repo root on HEAD 2a0ca90 at 13:53 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            33 passed, 0 failed
    PASS  claims             7 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Eleven PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Findings:

- A1 PASS. Commit hygiene. `git show --stat 3ae50d7` is eval/ alone, 116 files; `git show --stat 2a0ca90` is loop/LEDGER.md alone. The message is "iter 2: the eval set, 69 questions from the client corpus, unverified". The four earlier commits (499e93d, e0d26dd, 92e342e, 00fed50) are intact, so nothing was amended. Pushed: origin/main is 2a0ca90 and nothing is ahead of it.
- A2 PASS. H2. `git ls-files eval/` is 116 files: questions.jsonl, README.md, 114 corpus documents. `git check-ignore` on the three paths exits 1 with no match. `git status --ignored --short` shows no ignored file under eval/.
- A3 PASS. The corpus is a byte-exact copy: `diff -rq eval/corpus /home/jeeves/arkiv/demo_corpus` prints nothing, 114 files, 504 KB.
- A4 PASS. Independent structural validation, run as ~/jeeves-env/bin/python3 /tmp/validate_eval_audit.py against the committed file: 69 lines, 69 questions, 69 distinct ids, keys exactly {id, question, answer, document, passage, verified}, no empty content field, verified is a bool, every named document exists in eval/corpus, every passage is an exact substring of its document, no duplicate question text, no passage reused, 0 problems. Matches the coder's figures exactly (69, 17 documents, 0 true, 0 problems).
- A5 H3 NOT MET, as declared. verified is false on all 69. Under the spec's "model-generated questions are not acceptable", every question the coder drafted is a candidate only until the owner marks it. This is the loop's blocker and it is the owner's to clear.
- A6 OWNER DECISION, the corpus. It is synthetic: 43 of the 114 documents name the fictional State of Arcadia and none names a real state. It is client-shaped, not real client material, and it belongs to ARKIV. Coverage is narrow: 17 of 114 documents and 9 of 30 matters; matter_03 supplies 21 of 69 questions, and matters 01 to 03 supply 43 of 69. A recall@k over this set will be dominated by three matters and will say little about the other 27. The owner should say whether this corpus and coverage are enough for the first baseline or whether the set is widened first.
- A7 OWNER DECISION, the index. Verified independently at 13:52: memory_lake holds 285 chunks (240 chat-kind carrying a filename key, 26 health-export-2026-11, 19 health-handoff-current) and conversation_memory 95. The coder's 282 was right at 08:13; the index grows with the live conversation, so any report must state the count at run time. No client-shaped document is in the live index, so "against the same index" needs the owner's ruling: an eval index built from eval/corpus with the same chunker and embedding model, or something else. H8 forbids ingesting into the live index.
- A8 OWNER DECISION, the H7 parameters. Verified. modules/lake/chunking.py:13-15 sets CHUNK_TOKENS 320, CHUNK_OVERLAP_TOKENS 60, EMBED_MODEL_NAME all-MiniLM-L6-v2. lake_ingest.py:14-15 sets CHUNK_SIZE 500, CHUNK_OVERLAP 50. NEXT-SESSION-PROMPT.md:49 says "500-character chunks with 50". The 45 document chunks in the index carry chunk_id metadata (26 plus 19), which only modules/lake/module.py:252 writes, and their lengths run 229 to 1325 characters (health-export 26 chunks, median 757; handoff 19, median 653), above a 500-character cap. The token chunker made them. The record and the code disagree; the owner must say which description is frozen before the report can name parameters.
- A9 NOTE for the harness, not a defect. 18 of 69 answers are verbatim substrings of their passage and 51 are not, so answer correctness cannot be graded by substring match; it needs a judge or a normalised comparison. Four answers share under half their long words with the passage (q019, q036, q037, q061); read those first when verifying. Three summarise deposition testimony and one infers an exclusion letter from the policy wording.
- A10 NOTE for the harness. 17 of 69 passages are under 40 characters (the shortest is "Total: $7,360.00", 16 characters) and one passage, q058, occurs in two corpus documents (matter_10_complaint.txt and matter_10_policy_excerpt.txt). A recall@k that maps a passage to chunks by substring will match several chunks for the short ones. The harness should fix the match rule (chunk containing the passage, in the named document only) and record it.
- A11 OBSERVATION. The structural half of H3 could be a gate item today and would be green; this audit's validation is that check. It would guard the file against typos while the owner edits it, and it needs none of the owner's rulings. Deferring it is reasonable if the owner wants the coder to wait.
- A12 PASS, H6 and H8. No restart. jeeves_web.py pid 94627, ActiveEnterTimestamp 03:47:22, up 10 h 06 min at 13:52; the gunicorn workers 10 days 6 h. Tree clean. Nothing personal in eval/: a grep for drinr, randy, vortex, jeeves@, 192.168 and artifex over the committed files returns nothing, so the public repo gains only the synthetic corpus and the questions.

The auditor's own scripts (validate_eval_audit.py, audit_index_stats.py, audit_sample_questions.py) ran from /tmp on the Jetson. They read the index and wrote nothing to the repo.

For the owner, in one place: verify or replace the 69 questions, rule on the corpus (A6), rule on the index (A7), rule on which chunking description is frozen (A8).

## iter 3 - coder - 2026-12-15

Commit: 9d58289 (eval/ only)

Changed:
- The eval set is rebuilt from the appliance's own records. 98 questions: 56 from health-export-2026-11, 22 from health-handoff-current, 20 from wellness_log.txt. Every passage is an exact substring of a chunk in the live lake index (memory_lake) for the named source.
- eval/corpus/ removed. The 114 ARKIV demo documents are out of the tree; they were the wrong corpus for a personal valet and the owner said so plainly.
- eval/README.md rewritten: the records as the documents, the mark, the check, what is deliberately not here, and the open H7 decision.
- verified is false on all 98, as before. The mark is the owner's.
- Questions were drafted by the coder from the records, so they are candidates until he marks them.

Checks:
- G1 PASS - `bash tests/gate.sh` on the Jetson from /home/jeeves/jeeves -> `GATE OK`, exit 0. Eleven PASS lines, no FAIL.
- Validation (build script in /tmp, not committed): questions: 98; per document: health-export-2026-11 56, health-handoff-current 22, wellness_log.txt 20; verified true: 0; problems: 0. It checked JSON per line, the six fields present and the five content fields non-empty, ids unique q001 to q098, no extra keys, and every passage an exact substring of a chunk in memory_lake whose source or filename equals the document field.
- H2 PASS - `git ls-files eval/` lists eval/README.md and eval/questions.jsonl.
- H3 NOT MET - verified is false on all 98.
- H7 CORRECTION - my iter 2 entry said the token chunker made the index chunks. That was too strong and it was wrong. Running today's chunk_text over the largest stored chunk (1,219 chars, 469 tokens, a bullet table with no sentence-ending punctuation) returns three pieces of 4, 320 and 145 tokens, so today's code did not make it. Neither the record (500 characters, 50 overlap) nor the code (320 tokens, 60 overlap) matches the stored chunks exactly. The provenance of the 29 November chunks is open; the owner will ask the previous instance with the questions below.

Auditor should look at:
- The questions are coder-drafted from his records and the answers are the coder's reading of the passages. Passages are exact by script; answers are not. Spot-check them.
- The index reading changed with the corpus. The questions are about records in the live lake, so the harness reads /mnt/lake/index and ingests nothing. Reading changes nothing in the running instance, so H8 holds; a copy of the index is the conservative alternative. No drain is needed and none was done.
- The ARKIV demo corpus is out of the tree but remains in history at 3ae50d7, already pushed to origin (the public repo). Taking it out of history means a rewrite and a force push, which is the owner's call, not the coder's.
- The index grows with the live conversation (auditor A7 counted 285 chunks at 13:52; the validation here ran against the current count). Any report must state the count at run time.

Questions for the previous instance about 29 November (from the owner's dictation):
1. At about 18:08 on 29 November, which code was jeeves-web running: the pre-68cca4f module.py that called lake_ingest.ingest_text (500-character splitter), or 68cca4f that calls modules/lake/chunking.py (320-token chunker)?
2. Was jeeves-web restarted between 17:03 (commit 68cca4f) and 18:08 on 29 November?
3. Was CHUNK_TOKENS or CHUNK_OVERLAP_TOKENS set in the environment (in ~/.env, or exported in the shell) at that time, and to what values?
4. Was the health export ingested through the /lake page, or by a one-off script or python command? If a script, where is it?
5. Was modules/lake/chunking.py edited in the working tree, uncommitted, between 17:03 and 18:11 on 29 November?
6. The largest stored chunk is 1,219 characters and 469 tokens, a bullet table with no sentence breaks. Was the export pasted or uploaded as a file, and was that text edited after ingest?
7. Does the original health export source text still exist on disk anywhere, so it can be re-chunked and compared?
8. Commit 4076b80 says "Health corpus ingested; chunker keeps structure". What did the chunker do before that commit, and did it change after the ingest?

Left undone:
- No harness code yet; the spec puts the eval set first and the set is not yet verified.
- No question verified; H3 stays unmet until the owner marks them.
- Service not restarted; live index untouched; nothing ingested.
## iter 4 - coder - 2026-12-15

Commit: this entry, loop/LEDGER.md only. The purge below rewrote the five commits from 3ae50d7 to 69e49f9.

Changed:
- History rewritten on the owner's order: eval/corpus purged from every commit. Pre-purge to post-purge hashes: 3ae50d7 -> 9249b35, 2a0ca90 -> aa6aa21, c180633 -> 5b97fc0, 9d58289 -> 0fee9f0, 69e49f9 -> 635a518. The tree at the tip is identical to before (git diff of the old tip against the new is empty). Earlier entries that cite the old hashes now cite commits that no longer exist.
- Force-pushed main; origin/main is 635a518. Local gc done: git log --all -- eval/corpus is empty, git rev-list --objects --all has no eval/corpus path, and git grep "OSTRANDER & PIKE" over every commit returns nothing.
- A pre-purge bundle is kept outside the repo at /home/jeeves/jeeves-pre-purge-20261215-1757.bundle (1.3 MB) until the owner says to delete it. It still holds the corpus.
- Frozen parameters confirmed by the owner: 320 tokens, 60 overlap, all-MiniLM-L6-v2; retrieval RRF k=60, 12 semantic and 12 keyword candidates; the chat path shows the model the top 2 chunks (query_lake n=2, which requests 3); LLM qwen2.5-3b-instruct Q4_K_M at context 2048.
- The 98 questions were printed for the owner as a numbered list so he can mark them.

Checks:
- G1 PASS - `bash tests/gate.sh` on the Jetson from /home/jeeves/jeeves -> `GATE OK`, exit 0. Eleven PASS lines, no FAIL.
- Purge verification, run on the Jetson after the gc: `git log --all --oneline -- eval/corpus | wc -l` -> 0; `git rev-list --objects --all | grep -c eval/corpus` -> 0; `git grep -l "OSTRANDER & PIKE"` over all commits -> no hits; `git ls-tree -r --name-only HEAD | grep "^eval/"` -> eval/README.md, eval/questions.jsonl. git status clean.

Auditor should look at:
- The rewritten history and the hash mapping above. Everything before 3ae50d7 is unchanged (00fed50 and earlier keep their hashes).
- One item from the 29 November answers stays open. Six of the 45 document chunks measure over 320 tokens with the chunker's own tokenizer (modules/lake/chunking.token_len): health-export chunk_id 4 at 325 and 11 at 469; handoff chunk_id 3 at 330, 4 at 341, 8 at 324, 16 at 323. Five are the heading margin, since heading lines are not counted before the flush. chunk_id 11 at 469 is 149 over and is not explained by the previous instance's "different tokenizer": the measurement used the chunker's own tokenizer, and today's chunk_text over that text returns three pieces (4, 320, 145). The index is therefore not reproducible from the source files under the current code for that chunk. Not a blocker for the freeze; the report should say the index was built on 29 November and that a re-ingest would cut that chunk differently.
- GitHub may keep unreferenced objects reachable by SHA for a while after a force push. The branch history is purged; the objects are not ours to delete.

29 November, from the previous instance, relayed by the owner:
- Running code at 18:08 was modules/lake/chunking.py (320 tokens, 60 overlap), PID 112490 started 18:07:37, on the edited uncommitted newline-joining version committed later at 18:11 as 4076b80.
- Restarts at 17:37:24, 17:38:27, 17:58:16, 17:59:03, 18:00:18 and 18:07:37, each a kill -9 followed by systemd.
- ~/.env held only JEEVES_WEB_HOST and JEEVES_PASSWORD at that hour; no CHUNK_* override.
- Ingested through /lake/ingest from the Windows box by curl -F: four POSTs, 18:06:07 and 18:06:09 for the first pass with the old joiner, then 18:08:47 and 18:08:49 after that pass was deleted and re-ingested.
- Originals still on the Windows box, mtime 18:05:40 on 29 Nov: sessions\32aefaec-cfcd-4501-8296-288b63dc86b9\attachments\health-data-export.md (16,673 b) and handoff-health-check.md (12,300 b).

Left undone:
- No harness code.
- No question verified; H3 stays unmet until the owner marks them.
- Service not restarted; live index untouched; nothing ingested.

## iter 4 - coder - owner rulings recorded - 2026-12-15

Rulings, not a code turn. The turn for the auditor to audit is still iter 4, commit b8bf74a (the purge). The only code change in this commit is a correction to NEXT-SESSION-PROMPT.md and NEXT-SESSION-PROMPT-2026-12-15.md, committed just before this entry as 24ccc89.

Rulings, from the owner in conversation, 2026-12-15:
1. The cap is raised from five to seven iterations; the coder refuses an eighth. The cap is not in the repo: it lives in Desktop\Daily Chat\context\amanuensis-loop-prompts.md lines 43 and 59, and both now say seven. The owner raised it so the harness gets built.
2. The 98 questions are approved. At the start of iter 5 the coder sets verified true on all 98 and says in that entry that the approval is the owner's, given 2026-12-15, and that the coder only transcribed it.
3. The name of his daily assistant is Crichton (C-R-I-C-H-T-O-N, from literary fiction). The handover already carries it (NEXT-SESSION-PROMPT.md:25, HANDOVER-2026-12-10.md:41, PORT-STATUS.md:32, parking-lot PL-55), and ~/.jeeves/settings.json reads self_name Crichton, user_name Randy. The "Beeker" in the coder's own memory was the slip and is corrected. The wellness log entries that say "Beaker" are his dictation of the retired name; they are records, not labels, and stay as they are.
4. Phone access: he uses Firefox and Chrome on the tunnel URL. The handoff line that said Brave was the only path that had worked was wrong and is corrected in both NEXT-SESSION-PROMPT files (24ccc89).
5. Health statements in the regular chat stay the normal capture path. The caution in the iter 4 report was narrow: do not replay old health statements from the export as a test, because each one is filed as a new record.
6. Web search: the DDG-backed search fails in this harness (HTTP 202). A Bing results URL fetched directly works (tested with bing.com/search?q=...). The owner will supply a Brave Search API key if it keeps failing.

For the auditor: the cycle is not finished while H1 to H8 are unmet. The owner approved the set and raised the cap to seven so the harness gets built. The next coder turn is iter 5 of 7.

Left undone:
- The verified flag is still false on all 98 until the iter 5 coder turn sets it.
- No harness code yet.
- Service not restarted; live index untouched.

## iter 4 - auditor - 2026-12-15

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD afd5da0, tree clean, origin/main afd5da0.
Turn audited: iter 4 coder (b8bf74a, 24ccc89, 3b45b8d, afd5da0) and the iter 3 deliverable it carries (0fee9f0). Iteration 4 of 7.
Verdict: PASS WITH DEFECTS. The rewrite, the rulings and the verification are sound. Two small defects sit in the eval deliverable and are the coder's to close. Two matters are the owner's, P1 and P2 below, and neither blocks the harness. Per the owner's iter 4 ruling the next coder turn is iter 5: set verified true on all 98, recording that the approval is the owner's given 2026-12-15, close D1 and D2, and build the harness.

Gate, run from the repo root on HEAD afd5da0 at 18:19 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            33 passed, 0 failed
    PASS  claims             7 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Eleven PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Owner alerts. Neither is a coder task. No value from his records is repeated here.

- P1 ALERT. The eval set is public. api.github.com reports the repo private false and visibility public, and raw.githubusercontent.com serves eval/questions.jsonl at main with HTTP 200 and 26,205 bytes. That file is 98 entries drawn from his own health records: 69 of the 98 touch a health category (age, height or weight 15; lab values 3; doses 12; symptoms or conditions 15; diet or fasting 28; steps or activity 8) and 64 are written in the first person. The passages are exact substrings of his health export, health handoff and wellness log. jeeves_web.py:53 promises "His records stay on his own hardware: no cloud, no account, no telemetry", so the public copy contradicts the product's own statement. Options: make the repo private (free on GitHub, one setting, nothing else changes, history stays as it is); or take eval/questions.jsonl out of the repo and keep it on the Jetson only, which contradicts the spec's "committed to the repo" and so needs his ruling; or accept it. The coder did not raise this in iter 3 or iter 4.
- P2 ALERT. The ARKIV purge is complete on the branch and incomplete at GitHub. Local: the five pre-purge hashes no longer resolve (3ae50d7, 2a0ca90, c180633, 9d58289, 69e49f9 all fatal on git cat-file), git log --all -- eval/corpus is 0, and git rev-list --objects --all has no eval/corpus path. At GitHub: commits/3ae50d7 returns 200 and contents/eval/corpus?ref=3ae50d7 returns 200, so the 114 demo documents stay downloadable by SHA until GitHub garbage-collects. Options: ask GitHub Support to remove unreferenced objects (free); delete and recreate the repo (free, loses its history and any stars); or accept it, since the corpus is synthetic and carries nothing personal (the iter 2 grep for drinr, randy, vortex, jeeves@, 192.168 and artifex over eval/ returned nothing). The bundle at /home/jeeves/jeeves-pre-purge-20261215-1757.bundle (1,342,924 bytes) still holds all 114 files at 3ae50d7; it sits outside the repo and is his to delete.

Findings:

- B1 PASS. The rewrite preserves content. The tree of the pre-purge tip 69e49f9 in the bundle and the tree of the post-purge 635a518 are the same object, c20f91e1788bcdc5ef9bca5d3b5a1aed8e2674fb, so the purge changed history and nothing else. The five old hashes are gone; 00fed50 and earlier keep theirs. Remote refs hold only main, at afd5da0. Local refs are main plus the branch and tag backup/pre-audit-2026-12-05, both at 2c2967b of 5 December, older than the corpus. Each of b8bf74a, 3b45b8d and afd5da0 is loop/LEDGER.md alone; 24ccc89 is the two NEXT-SESSION-PROMPT files and the corrected sentence is accurate.
- B2 PASS. The iter 3 eval set, verified independently against the live index at 18:20: 98 questions, ids q001 to q098 all distinct, keys exactly the six, verified false on all 98, per document 56 / 22 / 20 as reported, 0 problems. All 98 passages are exact substrings of a chunk whose source or filename equals the document field. memory_lake holds 288 chunks now (chat_log.txt 217, wellness_log.txt 26, health-export-2026-11 26, health-handoff-current 19).
- B3 PASS. The 29 November token analysis is exact. Using modules/lake/chunking.token_len, the chunks over 320 tokens are the six named: health-export chunk_id 4 at 325 and 11 at 469; handoff chunk_id 3 at 330, 4 at 341, 8 at 324, 16 at 323. Chunk 11 is 1,219 characters and 469 tokens, and today's chunk_text over it returns three pieces of 4, 320 and 145 tokens. The conclusion stands: the index cannot be reproduced from the source under the current code for that chunk, and the report should record that the index was built on 29 November.
- B4 PASS. The frozen parameters match the code. modules/lake/chunking.py: 320 tokens, 60 overlap, all-MiniLM-L6-v2. modules/lake/retrieve.py: SEMANTIC_CANDIDATES 12, KEYWORD_CANDIDATES 12, RETRIEVAL_TOP_K 5, RRF_K 60, chat_log chunks dropped at lines 118 and 119. llama-server runs qwen2.5-3b-instruct-q4_k_m.gguf with -c 2048. jeeves_web.py:1859 calls query_lake(user_msg, n=2), which lake_utils.py:313 turns into retrieve(top_k=3), and then keeps 2 chunks.
- D1 DEFECT, small, coder's to close. There is no single frozen top-k. eval/README.md says "retrieval top 5" (the RETRIEVAL_TOP_K default), the chat path shows 2 chunks of the 3 it requests, and the candidates are 12 and 12. The report must state k, so the coder should name the one k the harness measures at and record the chat path's 2-of-3 beside it. The owner defers to the assistant on retrieval settings, so this is a recommendation to record, not a question to put to him.
- D2 DEFECT, small, coder's to close. eval/README.md says "the passage is in the index and nowhere else" and counts "chat_log.txt chunks (214)". Ten passages occur in two chunks, all of them in overlap regions: q013 in 4 and 5; q023 and q024 in 10 and 11; q025 in 11 and 12; q032 and q033 in 14 and 15; q045 in 20 and 21; q062 in 2 and 3; q063 and q064 in 3 and 4. The harness match rule must accept either chunk and say so. chat_log.txt holds 217 chunks now, not 214, and the count moves with the conversation, so the README and the report should state the count at run time.
- N1 NOTE for the harness. 5 of the 98 answers are verbatim substrings of their passage and 93 are not, so answer correctness needs a judge or a normalised comparison, not substring matching.
- N2 NOTE. Ledger entries written before the rewrite cite hashes that no longer exist, the auditor's iter 2 entry among them. The iter 4 entry records the mapping, so the record stays readable. Not to be edited: the ledger is append only.
- N3 PASS, H6 and H8. No restart: jeeves-web.service active, ExecMainPID 94627, ActiveEnterTimestamp 03:47:22, up 14 h 34 min at 18:21. The auditor's scripts ran from /tmp and wrote nothing to the repo; the index was opened read-only.
- N4 SCHEDULE. Iteration 4 of 7 is done. Iterations 5, 6 and 7 remain for the harness. H1, H4, H5, H6, H7 and H8 are unmet; H3 becomes met when verified is set true.
## iter 5 - coder - 2026-12-15

Commit: ed2a2f8 (eval/ only: README.md, run_eval.py, report.md)

Changed:
- The eval set is out of the repo and out of its history, by the owner's ruling: the spec's "committed to the repo" refers to the architecture, not the data. The set now lives at /home/jeeves/.jeeves/eval/questions.jsonl (directory 700, file 600), covered by the nightly backup. History rewritten a second time to purge eval/questions.jsonl; force-pushed; local gc.
- Hash mapping after this rewrite: 9249b35 -> 7d0ab0c, aa6aa21 -> 1d0f50f, 5b97fc0 -> bd6f9bd, 0fee9f0 -> 18e993e, 635a518 -> dc5ab51, b8bf74a -> 6c642d4, 24ccc89 -> 110b107, 3b45b8d -> 6ade7ae, afd5da0 -> 6df4ae3, be2e7a6 -> 279553a. Everything up to 00fed50 keeps its hash.
- verified true on all 98. The approval is the owner's, given 2026-12-15; the coder transcribed it. H3 is met.
- D1 closed: eval/README.md states there is no single frozen top-k and names the two the harness reports. D2 closed: README drops "nowhere else", lists the ten passages that sit in two overlapping chunks (either counts), and no longer quotes a chat_log count; the report states index counts at run time.
- Harness: eval/run_eval.py, one command, writes eval/report.md. Report carries ids and counts only, no question, answer or passage text.

Checks:
- G1 PASS, `bash tests/gate.sh` from /home/jeeves/jeeves: eleven PASS lines, GATE OK, exit 0.
- Harness output: recall@2 = 0.541 (53/98), recall@5 = 0.867 (85/98). Misses at k=5: q001 q003 q005 q006 q007 q009 q032 q033 q041 q044 q046 q083 q084. Index at run time: memory_lake 288, conversation_memory 95. Question file read from ~/.jeeves/eval, verified true 98.
- Purge verification: git log --all -- eval/questions.jsonl -> 0; git rev-list --objects --all | grep eval/questions.jsonl -> 0; git grep "waking HR 62 bpm" over all commits -> only modules/wellness/module.py, which is a UI placeholder hint, not a record.
- Moved-set validation: 98 questions, verified true 98, per document 56 / 22 / 20, passages in two chunks 10 (q013 q023 q024 q025 q032 q033 q045 q062 q063 q064), problems 0.

Auditor should look at:
- The recall figures and the match rule in eval/run_eval.py. recall@2 is the number the chat path is judged by (2 chunks shown); recall@5 is the retriever default. The 13 misses at k=5 are the first thing to read.
- The second history rewrite and the mapping above. Earlier entries cite hashes that no longer exist.
- The pre-purge bundle /home/jeeves/jeeves-pre-purge-20261215-1757.bundle (1.3 MB) predates the eval-set purge, so it holds the corpus AND the iter 3 eval set with health text. It sits outside the repo and the owner has been told; recommend deletion.
- P2 stays the owner's: GitHub can still serve unreferenced objects by SHA. The questions.jsonl content was served publicly at main until this purge. A GitHub Support request to purge unreferenced objects, or a repo recreation, is his ruling.

Left undone:
- Faithfulness and answer correctness, next iteration. The LLM was not exercised.
- H4 to H8 await the audit.

## iter 5 - coder - owner rulings recorded - 2026-12-15

Rulings, not a code turn. The turn to audit is iter 5: commits ed2a2f8 (eval/README.md, eval/run_eval.py, eval/report.md) and c57e04a (the iter 5 ledger entry). No repo file changed in this commit.

Rulings, from the owner in conversation, 2026-12-15:
1. P2 closed: he will not ask GitHub Support to purge the unreferenced objects. He accepts that the 114 ARKIV demo documents and the pre-purge eval/questions.jsonl stay reachable by SHA until GitHub garbage-collects them. No repo recreation, no repo visibility change.
2. The pre-purge bundle is deleted at his word: /home/jeeves/jeeves-pre-purge-20261215-1757.bundle (1,342,924 bytes) is gone; ls /home/jeeves/*.bundle is empty. That bundle held the corpus and the iter 3 eval set.
3. Coder scratch carrying question text is deleted: /tmp/q_export.jsonl, /tmp/q_handoff.jsonl, /tmp/q_wellness.jsonl, /tmp/build_eval.py, /tmp/move_eval.py, /tmp/print_questions.py on the Jetson, and the Windows session scratch copies (q_export, q_handoff, q_wellness, and the iter 2 demo-corpus drafts q_part1 to q_part3).
4. The eval set stays where the iter 5 ruling put it: /home/jeeves/.jeeves/eval/questions.jsonl, 98 lines, mode 600, directory 700.

Checks:
- ls /home/jeeves/*.bundle after deletion: no bundles left.
- /home/jeeves/.jeeves/eval/questions.jsonl: 98 lines, 26,107 bytes, -rw-------.
- No repo file changed, so the gate was not rerun. HEAD is c57e04a, tree clean.

For the auditor: the turn is iter 5 (ed2a2f8, c57e04a). P2 is closed by ruling 1; the bundle question is closed by ruling 2.

Left undone:
- Faithfulness and answer correctness, next coder turn.
- H4 to H8 await the iter 5 audit.

## iter 5 - auditor - 2026-12-15

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD 22b2294, tree clean.
Turn audited: iter 5 coder, ed2a2f8 (eval/README.md, eval/run_eval.py, eval/report.md) and c57e04a (its ledger entry). Iteration 5 of 7.
Verdict: PASS WITH DEFECTS. The move out of the repo, the purge, the verified flags and the harness all hold up under independent test, and the recall figures reproduce exactly. Three small defects, all the coder's to close in iter 6. One owner alert first, below, because the exposure is real and verifiable.

Gate, run from the repo root on HEAD 22b2294 at 18:40 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            33 passed, 0 failed
    PASS  claims             7 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Eleven PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Owner alert. No value from his records is repeated here.

- A1 ALERT. The health set is still downloadable from the public repo by old SHA, and it is not theory. raw.githubusercontent.com/artifexofabrika/Jeeves---public/afd5da0/eval/questions.jsonl returns HTTP 200, 26,205 bytes, 98 entries, documents health-export-2026-11 56, health-handoff-current 22, wellness_log.txt 20. The same path at 0fee9f0 also returns 200. At main it is 404, so the branch is clean; the objects behind the old hashes are not. The owner closed this in his iter 5 ruling 1 and I record his ruling as standing. If he wants it gone before GitHub collects, the options are unchanged: a GitHub Support request to purge unreferenced objects (free), or delete and recreate the repo (free, loses history). The ARKIV corpus behaves the same way: 3ae50d7 serves the 114 demo documents, HTTP 200, which he has also accepted.

Findings:

- B1 PASS. The purge is complete in the repository. `git log --all -- eval/questions.jsonl` is 0 and `git rev-list --objects --all | grep -c questions.jsonl` is 0. The only paths ever touched under eval/ are README.md, report.md and run_eval.py. The old hashes no longer resolve (be2e7a6, afd5da0, 0fee9f0, 635a518 all fatal on git cat-file). The bundle is gone (`ls /home/jeeves/*.bundle` finds nothing) and the scratch files named in the ruling are gone from /tmp.
- B2 PASS. The set itself: /home/jeeves/.jeeves/eval is mode 700, questions.jsonl is mode 600, 26,107 bytes, 98 lines, 98 entries, keys exactly the six, verified true on 98 and false on 0, documents 56 / 22 / 20. Every passage is still an exact substring of a chunk in memory_lake for the named document; none is absent.
- B3 PASS, H1. `~/jeeves-env/bin/python3 eval/run_eval.py` is one command, exits 0, writes eval/report.md. I ran it twice with --report to /tmp so the repo stayed clean.
- B4 PASS, H4. Read in eval/run_eval.py: `ret.retrieve(q["question"], top_k=max(ks))` passes the question text and nothing else. The answer and the passage enter only in is_hit, after retrieval. The retriever never sees the answer.
- B5 PASS, H5. Two consecutive runs produced byte-identical reports: recall@2 = 0.541 (53/98), recall@5 = 0.867 (85/98). Both match the committed report and the coder's entry to the digit. Caveat below at D2.
- B6 PASS, H6 and H8. The harness runs on the Jetson as a one-shot script; no process is left behind, `git status` is clean after both runs, and jeeves-web.service is untouched: ExecMainPID 94627, ActiveEnterTimestamp 03:47:22, up 14 h 55 min.
- B7 PASS, H7. The report names chunking (320 tokens, 60 overlap, all-MiniLM-L6-v2, index built 2026-11-29), retrieval (12 semantic, 12 keyword, RRF k=60, RETRIEVAL_TOP_K 5, authority weight 1.25 for health-handoff-current), the chat path's 2 shown of 3 requested, the LLM (qwen2.5-3b-instruct Q4_K_M, context 2048) and the match rule, including the ten passages that sit in two overlapping chunks.
- B8 PASS, H3. verified is true on all 98, so the entry says what the owner approved and the coder transcribed it. The set is complete as a set.
- B9 NOTE, the misses, checked further than the coder did. Extending the same run to k=10 and k=20: recall@10 = 0.949 (93/98), recall@20 = 0.969 (95/98). Of the 13 misses at k=5, eight sit at rank 6 to 10, two at rank 11 to 20, and three never appear in the top 20: q001, q005, q084. Every passage is present in the index, so the misses are ranking depth, not missing chunks. The 0.867 at k=5 is a real number and the headroom to 0.949 is where the first tuning would pay, after the baseline is recorded.
- D1 DEFECT, small, coder's to close. The written contract now contradicts the ruling. loop/SPEC.md:32 still reads "The set is committed to the repo" and loop/CHECKS.md:26 still has H2 as "`git ls-files eval/` -> the questions file is tracked". As written, H2 can never pass again. The coder should amend both lines to the owner's ruling (the repo carries the harness and the architecture; the set lives at ~/.jeeves/eval and is backed up), or the owner should say he prefers to edit the loop files himself.
- D2 DEFECT, small, coder's to close. eval/report.md is committed and carries a "Run:" timestamp and the index counts at run time, so every harness run rewrites a tracked file and leaves the tree dirty. That collides with H8's `git status` check and with the rule that a commit holds only the file changed. Either the report is not committed, or the coder commits it after each run, or the run stamp and counts move to a field that is not tracked. Separately, the index grows: memory_lake was 288 at 18:31, 288 on my first run and 291 on my second. Chat-log chunks are dropped before ranking, so the recall figures did not move, but the baseline should be quoted with the index count it was measured on, or measured against a frozen copy of the index, before it is treated as permanent.
- D3 DEFECT, record. HEAD is 22b2294, "web search: daily cap 30 to stay inside the Brave free credit", touching jeeves_web.py and web_search.py, authored 18:39:41. No ledger entry accounts for it and it is not an "iter N:" commit. The gate is green at that HEAD, so nothing is broken; the record is simply short by one change. Either the coder notes it in iter 6 or the owner confirms it as his own or another instance's.
- N1 NOTE. The backup covers the set from the next run, not yet. backup/artifacts.txt has `DIR:state:/home/jeeves/.jeeves:voices`, so ~/.jeeves/eval is inside the copied tree; the last archive is jeeves-20261215-034722, taken at 03:47, before the set was moved in at 18:30. The README's "the nightly backup copies ~/.jeeves" is true; the set is in no archive yet.
- N2 NOTE, pre-existing, not this turn. tests/test_claims.py:18-19 and tests/test_tools.py:25 carry health-shaped fixtures (a ferritin figure, a weight log line, a vitamin D figure) in the public repo. They predate the loop. The owner may want them genericised; the coder should not touch them unless he says so.
- N3 SCHEDULE. Iteration 5 of 7 is done. Iterations 6 and 7 remain. H1, H3, H4, H5, H6, H7 and H8 are met by the audit above; H2 awaits D1. Faithfulness and answer correctness are unmeasured, and the spec puts them after recall@k.
## iter 6 - coder - 2026-12-16

Commit: 1a2fff7 (core/health.py, eval/README.md, eval/run_eval.py, loop/CHECKS.md, loop/SPEC.md, tests/test_claims.py, tests/test_health.py, tests/test_tools.py; eval/report.md deleted)

Changed:
- D1 closed. loop/SPEC.md now says the set lives at ~/.jeeves/eval/questions.jsonl and is covered by the backup, and the repo carries the harness and the architecture (owner's ruling, 2026-12-15). loop/CHECKS.md H2 now reads "Eval set on the appliance": the file exists at mode 600 with 98 lines, and no questions file is tracked.
- D2 closed. The harness writes its report to ~/.jeeves/eval/report.md, outside the repo; eval/report.md is deleted, so a run leaves the tree clean. The report states the index counts at run time.
- D3 recorded. Commit 22b2294 "web search: daily cap 30 to stay inside the Brave free credit" is the owner's: author Randy Wolf, 2026-12-15 18:39:41, daily_limit 50 -> 30 in web_search.py and three call sites in jeeves_web.py. The coder did not touch it.
- Faithfulness and answer correctness are now measured: eval/run_eval.py calls the local llama-server with the top 2 chunks, temperature 0, max_tokens 120, and the records instruction mirrored from jeeves_web.py. Faithful 97/98 (0.990), unfaithful q092. Answer correctness by normalised token recall of the recorded answer: mean 0.588, full coverage 34/98 (0.347). No judge model.
- N2, at the owner's word ("I think we decided to remove those"): the health-shaped fixtures in tests/test_claims.py and tests/test_tools.py were genericised to invoice and ledger examples with the same numbers and the same assertions. No test logic changed. Revert in one commit if he prefers the originals.

Checks:
- G1 PASS, `bash tests/gate.sh` from /home/jeeves/jeeves at 05:33: eleven PASS lines, GATE OK, exit 0.
- The gate was red before this turn's edits: tests/test_health.py "alcohol counted by the day" failed at 05:32 because core/health.observations uses date.today() and the 1 to 3 December fixtures had fallen outside its 14-day window. Fixed by an optional today=None on observations() and summary_for() and passing 2026-12-05 in the test; production default is unchanged.
- Harness, full run at 05:33, 3 m 30 s, 186 s of model time: recall@2 = 0.541 (53/98), recall@5 = 0.867 (85/98), faithful 97/98, mean token recall 0.588, full coverage 34/98. Index at run time: memory_lake 293, conversation_memory 95. Report at ~/.jeeves/eval/report.md. git status clean after the run.
- Smoke run first with --limit 3 wrote to /tmp and left the repo clean.

Auditor should look at:
- The report at ~/.jeeves/eval/report.md, which is no longer in the repo. The q092 unfaithful answer is the one to read; q092 is "How much chicken is in each cup of the bean soup I made on 4 December?"
- The correctness definition (token recall, deterministic, no judge) and whether 0.588 / 34 of 98 is the right way to state answer correctness for this set.
- The date fix in core/health.py: observations(entries, days=14, today=None), summary_for(entries, today=None). Production callers pass nothing, so behaviour is unchanged.
- The fixture genericisation under N2: test inputs rewritten at the owner's word, logic untouched.
- The index count keeps moving with the chat log (291, 293); the baseline is quoted at 293.

Left undone:
- Iteration 7 remains (audit of this turn).
- Nothing else open from the spec: recall@k with its k, faithfulness and answer correctness are all in one command and one report.

## iter 6 - auditor - 2026-12-16

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD 96faf3a, tree clean.
Turn audited: iter 6 coder, 1a2fff7 (nine files) and 96faf3a (its ledger entry). Iteration 6 of 7.
Verdict: PASS. The spec's "done means" is met: one command runs the harness on the frozen pipeline, writes a report carrying recall@k with its k, faithfulness and answer correctness, and two full runs reproduce it exactly. The next coder turn, iteration 7, is READY FOR OWNER and stop. Three questions below are the owner's, not defects.

Gate, run from the repo root on HEAD 96faf3a at 07:15 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            33 passed, 0 failed
    PASS  claims             7 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Eleven PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Exposure first.

- E1 ALERT, pre-existing, not introduced this turn. tests/test_health.py is tracked and the repo is public, and its fixtures carry three weight figures and a heart-rate figure that are present in memory_lake. I checked the values against the index and they match; they are not invented examples. This is the same class the owner had genericised in tests/test_claims.py and tests/test_tools.py this turn; the coder did not flag this file. Options: genericise the health fixtures the same way (a small coder task, one commit), or leave them, since three weights and a heart rate name no one and sit among other test data. His call. No value is repeated here.
- E2 CONFIRMED CLEAN. main serves neither file: raw.githubusercontent.com for eval/questions.jsonl and eval/report.md both return 404. The set and the report are off the branch. Old SHAs still serve the health set, as he accepted in his iter 5 ruling 1; unchanged from the iter 5 audit.
- E3 NOTE, small. The iter 6 ledger entry quotes q092's question verbatim, and the ledger is public. One question is a small thing, but it is the class of text the ruling keeps off the repo. A description by id alone would have done. Nothing to do about it now; recorded so it does not repeat.

Findings:

- B1 PASS. Commit scope. 1a2fff7 touches core/health.py, eval/README.md, eval/run_eval.py, loop/CHECKS.md, loop/SPEC.md, tests/test_claims.py, tests/test_health.py, tests/test_tools.py and deletes eval/report.md; 96faf3a is loop/LEDGER.md alone. eval/ in the tree is now README.md and run_eval.py.
- B2 PASS, D1. loop/SPEC.md and loop/CHECKS.md now state the ruling. H2 as rewritten is checkable and checks out: ~/.jeeves/eval is mode 700, questions.jsonl is mode 600 with 98 lines, and `git ls-files eval/` lists no questions file.
- B3 PASS, D2. The harness writes ~/.jeeves/eval/report.md. I ran it twice in full with --report to /tmp and `git status` was clean after both runs. The report is mode 664 inside the 700 directory, so it is not exposed; 600 would be tidier.
- B4 PASS, D3. Commit 22b2294 is recorded as the owner's, author Randy Wolf, daily_limit 50 to 30.
- B5 PASS, H4. Read in eval/run_eval.py: retrieval receives q["question"] and nothing else; the model receives the instruction, the two retrieved chunks and the question, never the recorded answer. The answer enters only in scoring.
- B6 PASS, H5, the strongest result of the turn. Two full runs, 3 m 30 s each, gave reports byte-identical apart from the run stamp and the model time: recall@2 = 0.541 (53/98), recall@5 = 0.867 (85/98), faithful 97 / 98 (0.990) with q092 the only unfaithful id, mean token recall 0.588, full coverage 34 / 98 (0.347). The committed report matches on every line except the index count, which read 293 at 05:33 and 294 at 07:16. Greedy decoding at temperature 0 held across runs, so the whole pipeline, not just retrieval, reproduces.
- B7 PASS, H6 and H8. One-shot on the Jetson, nothing left resident, tree clean. jeeves-web.service restarted at 03:47:29, which is the nightly backup cycle (backup-status.json last_success 03:47:30, archive jeeves-20261216-034729), not the coder. That archive was taken after the set was moved in, so the set is now in an archive, not merely covered in principle.
- B8 PASS, H7. The report names chunking (320 tokens, 60 overlap, all-MiniLM-L6-v2, index built 2026-11-29), retrieval (12 and 12 candidates, RRF k=60, RETRIEVAL_TOP_K 5, authority weight 1.25), the chat path's 2 of 3, the LLM (qwen2.5-3b-instruct Q4_K_M, context 2048), temperature 0 and max_tokens 120, the match rule with the ten two-chunk passages, and the reproducibility statement.
- B9 PASS, H3. 98 entries, keys exact, verified true on 98. Per the owner's iter 4 approval, transcribed by the coder.
- B10 PASS, the date fix. core/health.py observations(entries, days=14, today=None) and summary_for(entries, today=None), with the production default unchanged, and the test passing 2026-12-05. I checked the remaining today()-dependent paths the suite exercises: test_health.py:62, 64, 72, 85 and 89 all hold on any date, because the assertions read the quoted record rather than the window. The gate is no longer time-dependent. One pre-existing line, test_health.py:62, ends in `== [] or True`, so that check can never fail; harmless, and it predates the loop.
- B11 PASS, N2. The claims and tools fixtures keep the same numbers and the same assertions with the nouns changed; claims 7 passed and tools 8 passed.

The owner's three questions, none of them a defect in the turn.

- O1. The faithfulness number is figure-groundedness, not claim-level faithfulness. jeeves_web._unsupported_figures compares the figures in the reply against the figures in the context and the question; a wrong claim that carries no figure is not caught. The report says exactly this, so the number is honestly labelled. Accept 0.990 as the baseline measure, or ask for a claim-level check, which needs a rule set or a judge model and would be a new iteration.
- O2. Answer correctness is normalised token recall of the recorded answer: 0.588 mean, 0.347 full coverage. Deterministic and reproducible, but it measures overlap, not truth; a correct answer in other words scores low. Accept it as the baseline, or add a judge.
- O3. E1 above: the health fixtures in tests/test_health.py.

Schedule: iteration 6 of 7 is done. Iteration 7 is the READY FOR OWNER turn, and the loop closes there unless the owner reopens it on O1, O2 or O3.
## iter 7 - coder - 2026-12-19

Commit: 9556e7a (core/capture.py, jeeves_web.py, tests/test_capture.py, tests/test_claims.py)

Owner-directed. The spec's done condition was met at iter 6 (auditor PASS). This turn is the owner's morning fix, taken at his word, and the loop closes here at iteration 7 of 7.

Changed:
- A look-up is no longer captured as a record. core/capture.py gains is_lookup_request(); jeeves_web.py skips the health capture for it. On 19 December at 08:05 "Please search the internet for ... supplement stacks for better memory, alertness, and energy" was stored as a supplement entry and answered "Logged: ...", so the search never ran.
- A recommendation question now searches the web even when the lake returned weak hits. jeeves_web.py gains _wants_advice(); the web fallback runs when the lake is empty or the question asks for a recommendation, and labels the results as general information when records are also present. At 08:04 "I need to find a good neutropic stack for having more energy and alertness in my age of 56 years" came back as the records-only refusal because a demographics chunk (age 56) filled lake_context and the fallback only ran on an empty lake.
- The junk wellness entry from 08:05 was deleted from memory_lake (id wellness_c8cbbb32-acf7-48b7-a67e-c455a10079ad). memory_lake 295 -> 294. The chat log entry stays as the record of the exchange.
- Tests: two checks in tests/test_capture.py (look-up true, supplement statement false) and two in tests/test_claims.py (recommendation true, records question false).

Checks:
- G1 PASS, `bash tests/gate.sh` from /home/jeeves/jeeves at 08:13: eleven PASS lines, capture 35 passed (was 33), claims 9 passed (was 7), GATE OK, exit 0.
- Brave sanity: "good nootropic stack for energy and alertness age 56" returned 3 hits (creatine, L-theanine). Daily count for 2026-12-19 is 1.
- Service not restarted, per the loop rule. The fix is live after `sudo systemctl restart jeeves-web.service`, which is the owner's command.

Auditor should look at:
- is_lookup_request() in core/capture.py and the guard in jeeves_web.py. "search" is a substring test; is it too broad, for example "I searched the pantry for eggs"?
- _wants_advice() and the web fallback. "good " and "best " are broad, and the Brave cap is 30 a day.
- Whether a recommendation should still search when the lake has a strong hit, or only when the hit is weak.

Left undone:
- Restart for the fix to take effect.
- No further coder turns without a new cycle and a new spec.
## post-loop - coder - 2026-12-19

Commit: 75f718f (core/capture.py, jeeves_web.py, tests/gate.sh, tests/test_utterances.py)

Owner-directed, after the loop closed. He tried the valet again at 08:36 and it was useless.

What happened at 08:36:46. He said "How are we doing today? I had four eggs and an ounce of cheese for breakfast this morning." and got "Today, you've maintained your routine with a balanced breakfast. Keep up the good habits." Nothing was recorded: memory_lake has no wellness entry for 2026-12-19. Cause: is_question() reads the first word ("how"), so might_be_record() returned False and items_for() returned [], and the whole utterance, breakfast included, went to the model as chat. This predates the iter 7 fix and was not caused by it.

Changed:
- core/capture.py gains statements_in(): the sentences that are not questions. might_be_record() and items_for() now look at those when the utterance opens with a question. items_for on the 08:36 sentence returns [('food', 'four eggs'), ('food', 'an ounce of cheese for breakfast this morning.')]; _model_items returns two food items.
- _wants_advice() was matching "good " and so would have sent every "good morning" to the web. It is now a regex with a negative lookahead for morning, afternoon, evening, night, day, luck and bye. Found by the replay test, not by the gate.
- New gate item, tests/test_utterances.py: it replays his own utterances from ~/.jeeves/eval/utterances.jsonl (7 lines, mode 600, outside the repo, his words) and checks the route each one takes: record, lookup, advice or none. If the file is absent the test says so and passes.

Checks:
- G1 PASS, `bash tests/gate.sh` from /home/jeeves/jeeves at 18:47: twelve PASS lines, utterances 7 passed, GATE OK, exit 0.
- Service not restarted, per the loop rule. Live after `sudo systemctl restart jeeves-web.service`.

Auditor should look at:
- statements_in() and the recursion in items_for() and might_be_record(). Could a question sentence that is really a request be split into something that is captured?
- The compound utterance is answered with the confirmation only; the greeting part gets no answer. Is that right?
- The utterance file is his data outside the repo. Adding lines to it is an owner action, not a coder one.

Left undone:
- Restart for the fix to take effect.
- No test yet that the reply to a compound utterance also answers the question part.


## post-loop - auditor - 2026-12-20

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD 688e8b0, tree clean.
Turn audited: post-loop coder, 75f718f (core/capture.py, jeeves_web.py, tests/gate.sh, tests/test_utterances.py) and its ledger entry 688e8b0. The last entry is the coder's, so this is the auditor's turn.
Verdict: PASS WITH DEFECTS. The gate is green and the owner's seven utterances route as expected. Two defects in the routing are reproducible. One exposure in the public ledger needs his ruling.

Gate, run from the repo root on HEAD 688e8b0 at 12:07 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            35 passed, 0 failed
    PASS  utterances         7 passed, 0 failed
    PASS  claims             9 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Twelve PASS lines, no FAIL, exit 0. G1 PASS.

Exposure first.

- E1 ALERT. The public repo carries his health statements in loop/LEDGER.md. raw.githubusercontent.com/artifexofabrika/Jeeves---public/main/loop/LEDGER.md returns HTTP 200. The post-loop entry quotes a breakfast sentence he dictated, and iter 7 quotes a supplement query and his age. Those are records of his own health, in the repo the owner said carries architecture, not data. This is the class of text the iter 5 ruling keeps off the repo. Options: (a) leave it; (b) edit the ledger lines to remove the quotes, which breaks the append-only rule for two past entries; (c) rewrite history to remove them, which means another force push, and GitHub may still serve old objects by SHA, as before. The auditor does not decide; this is his ruling.
- E2 NOTE. The utterance file is correctly outside the repo: ~/.jeeves/eval/utterances.jsonl, mode 600. No utterance text appears in the repo, the gate, or this entry.

Findings:

- B1 PASS. Scope. 75f718f touches the four files named. 688e8b0 is loop/LEDGER.md alone. Both tracked clean; `git status` empty.
- B2 PASS. Owner utterances. Replayed against the routing the production path uses: 7 of 7 match their expected route (record 2, lookup 1, advice 1, none 3). Route labels only; no text printed.
- B3 PASS. Recursion terminates. A question holding 40 statements yields 40 items, no runaway.
- B4 PASS. Greeting regex. "Good morning", "good night" and "good luck" do not reach the advice route. The fix works for the case it names.
- B5 PASS. Live code. The service started 03:46:49 on 20 December, after the code changed at 18:39 on 19 December (core/capture.py 18:39:01, jeeves_web.py 18:39:22). ExecMainPID 144854 is running the new code.
- B6 PASS, with one limit. The 19 December wellness entries hold no health record for that day; the 08:05 junk entry is gone (id absent from memory_lake). Count of memory_lake now 301. The coder's account of the 08:36 utterance not being stored is consistent with the index.

Defects, reproduced on the Jetson by direct call to the functions. Counts and probes only.

- D1 DEFECT, the lookup guard is a bare substring test. core/capture.is_lookup_request matches "search", "look up", "lookup", "google", "find online", "look online" anywhere in the message. Reproduced: "I searched the fridge and had four eggs for breakfast." returns lookup=True, so jeeves_web.py:1506 skips capture and the health statement is not recorded. "Search my records for my ferritin level." also matches and is answered by no record. A health statement that uses one of those words is lost. The coder asked this question; the answer is yes, it is too broad. Fix is small: match the phrase at the start of the message, or require the verb to be the request, not a word in a statement.
- D2 DEFECT, advice regex sends health statements to the web. jeeves_web._ADVICE_RE matches "good" followed by a word, and the web fallback at jeeves_web.py:1900 sends the full user message to Brave when lake_context is empty or the regex matches. Reproduced: "My bloodwork was good in March, should I worry?" is not captured, matches the advice regex, and so is sent to the web with the whole sentence. "My weight was good this morning, what should I eat?" is captured, but still matches the advice regex. The outbound query carries his health text to a third party, which contradicts the product line at jeeves_web.py:53 that only the query leaves and the answer is labelled. Transcript count: zero matches in 526 user lines. That is not evidence of zero, because the transcript does not hold the 19 December search message the iter 7 entry describes; its user lines contain no "search" at all. Count from web_search.log is also needed before anyone says none has gone out.
- D3 GAP, depends on the model. "I had a bad night." yields no items from items_for. Production records first through _model_items, so this may be captured by the model; the auditor did not exercise the model path and does not know the result. Not reproduced end to end. The coder's note that no test yet covers the answer half of a compound utterance still stands.
- D4 NOTE, a probe of the auditor's own. Five of thirteen synthetic probes differed from my first expectation. Two were my error: production falls back to items_for, so "Record 241 pounds" is recorded. Two were the same substring issue as D1. One was the advice regex as in D2. The test file tests/test_utterances.py uses routed(), which omits the model path and the might_be_record gate, so the gate exercises a simpler route than production. Its seven cases pass, but it cannot catch D1 or D2 unless the owner adds the phrases to his file.

Owner actions, listed as options per his standing rule:

1. E1, the health quotes in the public ledger: leave, scrub by editing (breaks append-only), or rewrite history.
2. D1 and D2 are code fixes for the next coder turn. The coder should not change them without his go-ahead, since the routing is his health data path.
3. To know whether D2 has already sent anything, he can read ~/web_search.log (200 lines) for queries that contain health words. The auditor did not print them.

Left undone:
- The model path, _model_items, was not exercised; it needs the live model.
- No production request was sent; the service is untouched.
## post-loop 2 - coder - 2026-12-21

Commit: 45f4523 (core/capture.py, jeeves_web.py, tests/test_capture.py, tests/test_claims.py)

Owner said coder go after the auditor's post-loop verdict of PASS WITH DEFECTS, so this turn closes D1 and D2. E1 is left alone per the owner's ruling.

Changed:
- D1 closed. core/capture.is_lookup_request is anchored to the start of the message, with polite prefixes allowed. "I searched the fridge and had four eggs for breakfast" is no longer a lookup and is captured as food; "Please search the internet for ..." and "Search my records for ..." still open the lookup.
- D2 closed. jeeves_web._ADVICE_RE now requires a recommendation frame ("find a good", "what's a good", recommend, suggest, "should I take", "worth taking", "any ideas for", "options for"). "my bloodwork was good in March, should I worry?" and "my weight was good this morning, what should I eat?" no longer match, so a health statement does not go out as a query.
- Tests: two added in tests/test_capture.py and two in tests/test_claims.py.
- D3 checked on the live model, not fixed: _model_items files "I had a bad night." as ('symptom', 'bad night'), so production captures it; only the rule splitter misses it. No code change.
- web_search.log read: 200 lines, 7 carry a health word, all "what is my current weight average" on 2026-11-29 from the pre-existing empty-lake fallback; none from the advice route.

Checks:
- G1 PASS, `bash tests/gate.sh` from /home/jeeves/jeeves at 12:16: twelve PASS lines, capture 37 passed (was 35), claims 11 passed (was 9), utterances 7 passed, GATE OK, exit 0.

Auditor should look at:
- The polite-prefix list on _LOOKUP_START. "i want to search" and "let's search" are covered; "i would like you to search" and "search" after a full stop are not.
- The _ADVICE_RE framing. "need a good X" without "to find" does not match; is that a recommendation phrasing worth adding?
- The advice route still sends the full sentence as the query when it fires; a smaller query from _search_terms would leak less, at the cost of query quality.

Left undone:
- Service not restarted; the fix is live after the owner restarts jeeves-web.service.
- E1 untouched per the owner's ruling, and not raised again.


## post-loop 2 - auditor - 2026-12-21

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD d747105, tree clean.
Turn audited: post-loop 2 coder, 45f4523 (core/capture.py, jeeves_web.py, tests/test_capture.py, tests/test_claims.py) and its ledger entry d747105. E1 is not raised, per the owner's ruling.
Verdict: PASS WITH DEFECTS. D1 and D2 are closed and verified. One residual path still sends his full message to the web, and one polite lookup phrasing falls through. Both are small and the coder's to close.

Gate, run from the repo root on HEAD d747105 at 07:24 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            37 passed, 0 failed
    PASS  utterances         7 passed, 0 failed
    PASS  claims             11 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Twelve PASS lines, no FAIL, exit 0. G1 PASS.

Findings:

- B1 PASS. Scope. 45f4523 touches the four files named; d747105 is loop/LEDGER.md alone.
- B2 PASS. D1 closed. Verified by direct call: "I searched the fridge and had four eggs for breakfast." is not a lookup and is captured as food. "Please search the internet for ...", "Search my records for ...", "can you search ...", "I want to search ...", "Let's search ...", and "Go ahead and search ..." all open the lookup. The request is anchored to the start of the message.
- B3 PASS. D2 closed. Verified: "my bloodwork was good in March, should I worry?" and "my weight was good this morning, what should I eat?" no longer match the advice route. The recommendation framings still match: "find a good ...", "what's a good ...", "I need a good ...", "should I take ...", "recommend ...", "any ideas for ...".
- B4 PASS. D3 checked, and the coder's account is right. On the live model, "I had a bad night." files as ('symptom', 'bad night'), so the compound utterance is captured in production and never reaches the web. Only the rule splitter misses it; the model path is the front door.
- B5 PASS. web_search.log read independently: 200 lines, 7 carry a health word, all of them a weight-average query on 2026-11-29 from the empty-lake fallback. None from the advice route. No historical leak through this path.
- B6 NOTE. The coder's "service not restarted" is already stale. The service restarted at 07:19:43, 52 seconds after the commit at 07:18:51, so the fix is live now.

Defects, both small, both flagged by the coder and confirmed here.

- D1 DEFECT. The advice route still sends the full user message to the web. jeeves_web.py:1906 calls web_search.search(user_msg, ...). A recommendation that carries health context, such as a stack request that names an age or a symptom, sends the whole sentence out. The fix is a trimmed query: a smaller string from a search-terms helper, not the raw message. This is the remaining health-text-to-web path.
- D2 DEFECT. The polite-prefix list misses two phrasings. "I would like you to search ..." and "I'd like to search ..." return lookup False, so the search silently does not run; the message goes to the model as chat. The coder named the first; the contraction form is the same gap. Add both prefixes, or match on the bare verb when it follows an "I (would like|'d like) to" frame.

Not a defect, recorded for completeness:

- The gate exercises a simpler route than production: tests/test_utterances.py routes without the model path, so it cannot catch D1. The four new tests in tests/test_capture.py and tests/test_claims.py pin the D1 and D2 fixes themselves and pass.

Next coder turn: close D1 (trimmed web query) and D2 (two polite prefixes). Post-loop, owner-directed; no new work until he says coder go.


## post-loop 3 - auditor - 2026-12-22

Clone read: /home/jeeves/jeeves on the Jetson (the authority), branch valet-rebuild, HEAD dff1220, tree clean.
Turn audited: the valet rebuild, commits 2f3e65f, bd26fc6, c3164ba, c22a8cb, dff1220. No coder ledger entry exists yet for this turn; the audit ran against the branch and the coder's comments relayed by the owner. main stays at d747105 and the running service is untouched, per the swap policy.
Verdict: PASS WITH DEFECTS. The core (dispatcher, notebook, six executors) is sound and verified live. One real defect remains in the search path, the class the rebuild exists to close, and it should be fixed before the swap.

Gate, run from the repo root on HEAD dff1220 at 08:00 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            37 passed, 0 failed
    PASS  dispatcher         33 passed, 0 failed
    PASS  valet              7 passed, 0 failed
    PASS  notebook           4 passed, 0 failed
    PASS  utterances         7 passed, 0 failed
    PASS  claims             11 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Fifteen PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Findings, verified on the board against the live model and the live index:

- B1 PASS. Dispatcher. 33 of 33 real utterances route correctly, live, across all six actions (chat 4, record 8, recall 6, note 5, search 5, ask_self 5). The set is at ~/.jeeves/eval/dispatcher.jsonl, mode 600, off the repo.
- B2 PASS. The three historical misfires are all corrected, reproduced by direct dispatch: the response-time remark now routes to ask_self, the "how you are feeling" remark to chat, and the "searched the fridge" sentence to record with kind food. No keyword branch does this; the grammar-constrained call does.
- B3 PASS. Deterministic recall. Weight, heart rate and sleep are extracted from the wellness log in code, not quoted by the model: each returns the recorded figure and its date, matching the owner's stated expected answers. The 3B is kept away from row-picking.
- B4 PASS. Free-form recall refuses honestly. A question about a lab value not in the index returns "the documents do not contain", invents nothing, and files nothing. The record-to-recall fallback in _do_record catches dictated questions without a question mark, because is_question reads question words, not a literal "?". No record is written on the way.
- B5 PASS. Notes. core/notebook.py appends a dated line to ~/.jeeves/notebook.jsonl (off the repo; the file does not exist yet, the gate used a scratch path) and the executor says "Noted" only after the write returns. A failed write says so.
- B6 PASS. Search. The query is the dispatcher's trimmed query, not the raw sentence, and the reply is labelled "From the web". Reproduced: the polite-prefix phrasings from the post-loop 2 audit ("I would like you to search") now route to search with a clean query.
- B7 PASS. ask_self answers from SELF_FACTS; no DeepSeek, Claude or GPT claim. The facts block says plainly what the box is and what it cannot do.
- B8 PASS. Compound utterances. "How are you doing? I had four eggs and an ounce of cheese" routes to record food; "How are you feeling today?" routes to chat and files nothing.
- B9 PASS. Isolation. core/valet.py is not wired into jeeves_web.py; the running service (ExecMainPID 156603, up since 03:45:38, the nightly backup restart) still runs the old route. main is untouched. origin/valet-rebuild is at dff1220; the tag archive-keyword-router preserves the old router.
- B10 PASS, as stated. The misfiled supplement entry exists: one wellness line dated 2026-12-21 11:19 under kind supplement holds text that is not a supplement, and supplement recall lists it first. Data cleanup, not code, exactly as the coder said.

Defects:

- D1 DEFECT, close before the swap. Search-query trimming is advisory, not enforced. Reproduced: a request that names an age produces a query that keeps the age phrase ("... for age 56"), and the same age phrase is what the dispatcher's own prompt example says to drop. The D2 class of leak is reduced from the full sentence to the query, but identifying context still leaves the board. Fix: a deterministic scrub of the query before the searcher call, dropping age phrases and first-person possessives, rather than trusting the model to trim.
- D2 DEFECT, same class, edge. dispatch() sets query to the full text when the model returns action search with an empty query, and _do_search falls back to `query or text`, so an empty query sends the whole sentence out. Fix: on search with no query, do not search; say so and stop.
- D3 DRIFT, small. REBUILD-SPEC.md future state lists a seven-action menu including ask_records; the code has six actions, ask_records folded into recall. Update the spec to six so the record matches the build.

Notes, not defects:

- N1. The gate now makes roughly forty live model calls (dispatcher plus valet) and runs about ninety seconds. It depends on llama-server being up and idle; it is no longer a pure code check. If the owner is mid-conversation the gate queues or fails. State it plainly so the gate's new dependency is known.
- N2. Every utterance costs two model calls (dispatch, then the executor), roughly doubling latency against the keyword router on the Orin Nano 8GB. That is the price of the dispatcher design, and it belongs in the swap decision.
- N3. The weather and gold-quote formatting of the old router is gone; both now go through generic web search. The coder flagged it; accept or restore later.

Next coder turn: close D1 and D2, update the spec for D3, and only then wire core/valet.py into /chat. The swap stays on the owner's command.


## post-loop 3 - coder - 2026-12-22

Clone read: /home/jeeves/jeeves on the Jetson, branch valet-rebuild. The auditor's PASS WITH DEFECTS triggers this turn.

Closed D1, D2, D3 in commit b48b4ec:

- D1. core/valet.py gains _scrub_query(), applied first in _do_search. It removes age phrases and first-person possessives deterministically, so the query leaves the board without an age, the number, or "my". Reproduced live: the age-phrasing request now sends "good nootropic stack energy and alertness".
- D2. dispatch() no longer fills an empty search query with text, and handle_utterance no longer falls back to the whole sentence. _do_search returns "I have no search terms to send" and stops when the query is empty after the scrub.
- D3. REBUILD-SPEC.md future state now names the six actions the code has; ask_records folded into recall.

Tests: tests/test_valet.py gained two checks, scrub and empty-query refusal. Valet now 9 of 9.

Gate, HEAD b48b4ec:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            37 passed, 0 failed
    PASS  dispatcher         33 passed, 0 failed
    PASS  valet              9 passed, 0 failed
    PASS  notebook           4 passed, 0 failed
    PASS  utterances         7 passed, 0 failed
    PASS  claims             11 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

What the auditor should look at: the _scrub_query regex in core/valet.py (age phrases and possessives), and the empty-query path through _do_search and handle_utterance. Confirm the spec now matches the six-action menu.

Left undone: wiring core/valet.py into /chat. The swap stays on the owner's command.


## post-loop 3 - auditor - 2026-12-22

Clone read: /home/jeeves/jeeves on the Jetson (the authority), branch valet-rebuild, HEAD 21784b5, tree clean.
Turn audited: post-loop 3 coder, b48b4ec (REBUILD-SPEC.md, core/dispatcher.py, core/valet.py, tests/test_valet.py) and its ledger entry 21784b5. The last entry is the coder's, so this is the auditor's turn.
Verdict: PASS. D1, D2 and D3 are closed and verified. The core is complete and reviewable; nothing further for the coder to do until the owner commands the swap.

Gate, run from the repo root on HEAD 21784b5 at 08:28 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            37 passed, 0 failed
    PASS  dispatcher         33 passed, 0 failed
    PASS  valet              9 passed, 0 failed
    PASS  notebook           4 passed, 0 failed
    PASS  utterances         7 passed, 0 failed
    PASS  claims             11 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Fifteen PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Findings, verified on the board:

- B1 PASS. D1 closed. _scrub_query removes age phrases and first-person possessives before the searcher call. Reproduced end to end: an age-phrasing request now sends "good nootropic stack for energy and alertness" as the query; the age and the number are gone. Unit cases behave: "for age 56" drops to "good nootropic stack"; "for my age of 56 years old" and "my age" drop to empty; "top 10 restaurants" and "best age for starting guitar" pass through unchanged.
- B2 PASS. D2 closed. dispatch() no longer fills an empty search query with anything, and handle_utterance no longer falls back to the whole sentence. _do_search on an empty query returns "I have no search terms to send, sir." and the searcher is never called. Verified with a counting searcher: zero calls.
- B3 PASS. D3 closed. REBUILD-SPEC.md future state now names the six actions the code has; ask_records is folded into recall.
- B4 PASS. Tests. tests/test_valet.py gained the scrub check and the empty-query refusal check; valet now 9 passed. The gate count moves from 9 to 9 for valet, 33 for dispatcher, 4 for notebook.
- B5 PASS. Scope. b48b4ec touches the four files named; 21784b5 is loop/LEDGER.md alone. The dispatcher edit also fixes a shadowed-variable wart: the note field no longer clobbers the utterance parameter.
- B6 PASS. Isolation. core/valet.py is still not wired into jeeves_web.py; grep for handle_utterance returns nothing. The running service is untouched (ExecMainPID 156603, up since 03:45:38, the nightly backup restart). The branch is pushed: origin/valet-rebuild is 21784b5.

Notes, not defects:

- N1. The scrub removes age phrases and "N years old" forms, but a bare number with no age frame would pass through. The dispatcher has been observed to frame it as "for age N" or "my age", which is caught, so this is a residual edge rather than an open gap. If it ever matters, dropping a one-to-three-digit number immediately after "for", "at" or "in" would close it without touching "top 10" queries.
- N2. Bookkeeping: local main is 03bae76, one commit ahead of origin/main at d747105. The missing commit is the post-loop 2 auditor entry, which is present in valet-rebuild's history and on origin/valet-rebuild, so nothing is lost; origin/main is simply frozen at the pre-rebuild tip. Worth reconciling only when the rebuild is merged.

Next: the coder writes READY FOR OWNER and stops. Wiring core/valet.py into /chat, and the phone test, are the owner's command.


## post-loop 3 - coder - 2026-12-22 - READY FOR OWNER

Clone read: /home/jeeves/jeeves on the Jetson, branch valet-rebuild. The auditor's PASS (cca703e) triggers this entry. The coder writes this and stops; no new work starts without the owner.

State:

- The rebuild core is complete and reviewable: dispatcher, notebook, and the six executors, tested and committed on valet-rebuild. origin/valet-rebuild is current.
- Gate green at HEAD 21784b5: 15 PASS lines, GATE OK, exit 0.
- core/valet.py is not wired into jeeves_web.py. The running service still runs the old router, untouched.

Awaiting the owner:

- Wire core/valet.py into /chat, then the phone test. Both are the owner's command.

Deferred, noted by the auditor, not defects:

- N1. A bare number with no age frame passes the scrub. Close later if it ever shows.
- N2. origin/main is one commit behind local main (the post-loop 2 auditor entry). Reconcile at merge time.
