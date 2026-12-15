# Architecture recovery (SS-23)

- `v1-recovered.mmd` / `.png` — architecture of Version 1.0 recovered from the code at tag `v1.0`
  (Claude Code prompt: "Analyse this codebase and draw a Mermaid diagram of its architecture: layers, main modules and
  their dependencies. Only include what exists in the code.").
- `v2-planned.mmd` / `.png` — planned Version 2.0 architecture showing where the AI components fit.

Checked against the code: module imports (`ast`), router prefixes and the 9 `__tablename__` entries in `models.py`.
