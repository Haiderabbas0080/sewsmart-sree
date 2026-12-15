# Impact analysis — SS-12 AI-recommended tailors (Perfective)

**Change request:** "As a customer, I want the app to recommend tailors that match my design, budget and past orders,
so that I find the right tailor faster." Enhances v1.0 story SS-3 (browse and filter tailors).

**Prompt used (Claude Code):**
> I want to add AI tailor recommendations (top 5 tailors for a customer's design keywords, budget and past orders,
> with a match reason and a fallback to the normal list). Do an impact analysis on this codebase: list the files,
> classes, database tables and screens that must change, and the risks.

## 1. Files and classes

| File | Element | Change | Type |
| --- | --- | --- | --- |
| `backend/app/ai/recommender.py` | `TailorRecommender` (new) | TF-IDF text model + scoring (similarity, rating, budget fit) | New |
| `backend/app/ai/__init__.py` | package (new) | — | New |
| `backend/app/routers/tailors.py` | `recommended()` endpoint (new) `GET /api/tailors/recommended` | Builds customer profile, calls recommender, falls back to empty list on error | Modified |
| `backend/app/routers/tailors.py` | `summary()`, `rating_of()` | Re-used, **not changed** (`rating_of` is also imported by `routers/reviews.py`) | Read only |
| `backend/app/security.py` | `require_role("customer")` | Re-used for the new endpoint | Read only |
| `frontend/app.js` | `viewTailors()` | New "Recommended for you" section with match % and reason above the filtered list | Modified |
| `frontend/styles.css` | `.rec`, `.match` | Styles for the new section | Modified |
| `requirements.txt` | `scikit-learn` | New dependency (COTS ML library) | Modified |
| `tests/test_v2_ai.py` | new tests | Ranking, budget, past orders, fallback | New |

## 2. Database tables

| Table | Use | Change |
| --- | --- | --- |
| `tailor_profiles` | categories, bio, city, experience → tailor text | Read only |
| `garment_prices` | garment types and prices → text + budget fit | Read only |
| `portfolio_items` | titles → tailor text | Read only |
| `reviews` | average rating → score | Read only |
| `orders` | customer's past garment types → customer profile | Read only |

No new table and no migration: recommendations are computed on request.

## 3. Screens

| Screen | Change |
| --- | --- |
| Find a tailor (`#/tailors`) | New "Recommended for you" cards (top 5, match %, reason). Filters still work. |
| Tailor profile, order, chat, review screens | No change |

## 4. Risks

| Risk | Mitigation |
| --- | --- |
| Poor matches when a customer has no history and no keywords | Fall back to rating + budget; show the normal list below |
| ML library error or slow response blocks browsing | Endpoint catches errors and returns an empty list; browse list (SS-3) never depends on it |
| New dependency size / version change | Pin `scikit-learn` major version in `requirements.txt` |
| Breaking SS-3 or SS-10 by editing shared helpers | Do not change `summary()` / `rating_of()`; v1.0 tests must still pass |

## 5. What we corrected in Claude Code's first output

- The first draft proposed a new `recommendations` table to store results. We removed it: results are cheap to compute
  on request and a stored table would go stale whenever a review or price changes.
- The first draft planned to move `rating_of()` into the AI module. We kept it in `tailors.py` because
  `routers/reviews.py` imports it (SS-10); moving it would break the review endpoint.
- Added the `orders` table (past garment types) to the read list — the first draft only listed tailor tables, but the
  story says "based on past orders".
