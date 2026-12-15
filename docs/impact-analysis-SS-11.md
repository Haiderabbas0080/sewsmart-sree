# Impact analysis — SS-11 Fix: session token never expires (Corrective)

**Problem report:** In v1.0 the login token (JWT) has no `exp` claim, so a stolen token works forever.
Found in the Sprint 1 review. Enhances / fixes v1.0 story SS-2 (log in and log out).

**Prompt used (Claude Code):**
> The JWT created at login never expires. I want a 30-minute access token and a refresh token.
> Do an impact analysis on this codebase: list the files, classes, database tables and screens that must change,
> and the risks.

## 1. Files and functions

| File | Element | Change |
| --- | --- | --- |
| `backend/app/security.py` | `create_token()` | Add `exp` (30 min) and `type: access`; new `create_refresh_token()` (7 days, `type: refresh`) |
| `backend/app/security.py` | `current_user()` | Reject expired tokens (401 "Session expired") and refresh tokens used as access tokens |
| `backend/app/routers/auth.py` | `login()` | Return `refresh_token` as well |
| `backend/app/routers/auth.py` | `refresh()` (new) `POST /api/auth/refresh` | Issue a new access token from a valid refresh token |
| `backend/app/schemas.py` | `TokenOut`, `RefreshIn` | Add `refresh_token` field; new request model |
| `frontend/app.js` | `session`, `api()` | Store refresh token; on 401 try one refresh, then log out |
| `tests/test_v2_security.py` | new tests | Expiry, refresh, wrong token type |

Every protected endpoint uses `current_user()` / `require_role()`, so the fix applies everywhere with one change.

## 2. Database tables

None. Tokens are stateless; no table changes.

## 3. Screens

Login screen behaviour is unchanged. All logged-in screens: when the access token expires the app refreshes it
silently; if the refresh token has also expired the user is sent to the login screen.

## 4. Risks

| Risk | Mitigation |
| --- | --- |
| Users logged out unexpectedly | Silent refresh in `api()` before giving up |
| Old v1.0 tokens without `exp` still accepted | `current_user()` requires `exp` and `type`; old tokens get 401 and the user logs in again |
| Refresh loop on repeated 401 | Refresh is tried once per request |

## 5. What we corrected in Claude Code's first output

- The first draft suggested storing sessions in a new `sessions` table. We kept tokens stateless (no table) to keep
  the change small; logout still deletes tokens on the client.
- The first draft missed the frontend: `api()` in `frontend/app.js` cleared the session on any 401. We added it to
  the list, otherwise users would be logged out every 30 minutes instead of refreshed.
