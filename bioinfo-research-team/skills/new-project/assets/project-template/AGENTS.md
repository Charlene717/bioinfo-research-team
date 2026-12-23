# AGENTS.md — {{PROJECT_NAME}}

For ChatGPT / Codex and any other agent that reads `AGENTS.md`. **The full conventions are in `CLAUDE.md`; read it first and follow it.** The points below are the ones that hooks enforce in Claude Code and that you must enforce yourself here.

- **Never modify, move, delete, decompress in place or overwrite anything under `data/raw/`** (only `MANIFEST*` and `README*` may be written). Derive into `data/processed/`. Run `make verify-raw` before every analysis.
- Start of session: read `PROJECT.md` and `notebook/HANDOFF.md`, then run `make gates`.
- End of each phase and before stopping: update `notebook/HANDOFF.md` and the team minutes `notebook/MEETING-MINUTES.md` (decisions and who took them, what each member said, open items); `make minutes` writes the Word copies.
- Minimum test command: `make test` (smoke, trap, baseline and regression tests). Run it before reporting results.
- Team members are role skills named `role-<member>`; auditors (`role-biostatistician`, `role-peer-reviewer`, `role-reproducibility-engineer`) run in a fresh sub-agent or conversation.
- Never read a large data file whole; inspect with `head`, summaries or a script. On a cluster follow `docs/compute.md`.
- Do not commit data, secrets or anything under a `private/` folder.
