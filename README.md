# SewSmart — SREE Term Project (SESE4143)

SewSmart is a tailoring marketplace that connects customers with women tailors.
This repository is the **Software Re-engineering term project** of group *SewSmart*
(Haider Abbas — Team Lead, Muhammad Sufyan — Member). It is separate from any FYP code.

- **Version 1.0** (tag `v1.0`): simple marketplace, no AI — stories SS-1 to SS-10.
- **Version 2.0** (Sprints 3–5): AI re-engineering — stories SS-11 to SS-18.

Jira project key: `SS`. Every commit message starts with its Jira key, e.g. `SS-3: Add tailor browsing`.

## Tech stack

| Layer | Technology |
| --- | --- |
| Web client | HTML, CSS, plain JavaScript (single page, hash routing) |
| API | Python 3, FastAPI |
| Data | SQLite through SQLAlchemy |
| Auth | bcrypt password hashing, JWT bearer tokens |

## Run it

```bash
pip install -r requirements.txt
python -m backend.seed            # demo tailors and customers (password: password123)
uvicorn backend.app.main:app --reload
```

Open http://127.0.0.1:8000 — log in as `haider@example.com` (customer) or `ayesha@sewsmart.pk` (tailor).

## Tests

```bash
python -m pytest tests
```

## Version 1.0 stories

| Key | Story |
| --- | --- |
| SS-1 | Register an account (customer / tailor) |
| SS-2 | Log in and log out |
| SS-3 | Browse and filter tailors |
| SS-4 | View tailor profile and portfolio |
| SS-5 | Upload a design image |
| SS-6 | Place a stitching order |
| SS-7 | Accept / reject order and update status (tailor) |
| SS-8 | Track order status |
| SS-9 | Chat with tailor |
| SS-10 | Rate and review a tailor |

## Version 2.0 progress (Sprint 3)

| Key | Change | Type | Status |
| --- | --- | --- | --- |
| SS-11 | Access tokens expire after 30 minutes; refresh token endpoint | Corrective | Done |
| SS-12 | AI tailor recommendations (scikit-learn TF-IDF) with fallback | Perfective | Done |

Docs: `docs/impact-analysis-SS-11.md`, `docs/impact-analysis-SS-12.md`, `docs/cots-selection.md`,
`docs/architecture/` (recovered v1.0 and planned v2.0 Mermaid diagrams).
