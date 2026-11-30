# Publication sanitization implementation plan

> **For agentic workers:** Use superpowers:executing-plans for this maintenance operation.

**Goal:** Remove private operator identifiers from reachable Git history and downloadable
GitHub copies before public visibility; keep the repository private.

**Architecture:** Private ignored backup, deterministic historical text/identity rewrite,
then explicit leased ref updates. Replace operator chronicles with neutral summaries;
retain API evidence, application behavior and synthetic protocol fixtures.

**Tech Stack:** Git, git-filter-repo, Python 3.13, uv, GitHub CLI.

**Spec:** The owner's instruction in this chat to remove the listed operator data.

## Global constraints

- No KIX calls, credential reads, private profile changes or public visibility change.
- Do not publish backup, replacement map or pre-cleanup ref inventories.
- Rewrite all local branches/tags and only the inventoried remote branch/tag refs.
- Author, committer and tagger identity becomes a clearly generic project identity.
- Remote updates use exact old-OID leases; concurrent changes block the update.
- Existing GitHub commit caches are a separate residual risk, not proof of complete erasure.

## Review focus

- Old branches/tags can reintroduce data: scan every reachable blob and identity.
- Archives/CI metadata can retain copies: remove old runs/artifacts and old release assets.
- Replacement must not mutate protocol behavior: run full suite and distribution checks.
- GitHub cached old objects may remain: probe and document separately, stay private.
- Later commits can reintroduce identity: set repository-local generic commit identity.

## Tasks

- [x] Save ignored private bundle and remote ref inventories; establish failing identifier scan.
- [x] Build reviewed deterministic rewrite, clean current docs and all reachable historical refs.
- [x] Run identifier/secret scans, review and required tests/build/STDIO checks.
- [ ] Update remote refs with leases; remove affected old downloadable GitHub copies.
- [ ] Publish rebuilt patch, check CI and fresh remote clone, document residual cache boundary.

Ruling: execute the user's explicit cleanup request without another routine approval loop.
Rewriting the named data and removing its old downloadable copies are within this request;
new public visibility is not. The ignored backup remains local and private.
