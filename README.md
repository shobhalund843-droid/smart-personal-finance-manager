# Smart Personal Finance and Expense Management System

A multi-user local personal finance and expense management application built with **Python**, **Streamlit**, **SQLite**, **PyJWT**, **pytest**, and **GitHub Actions** (SZABIST University Larkana Hackathon — Problem 1). Currency is displayed in **Rs.**

---

## Architecture Overview

The application strictly enforces a 3-layer separation of concerns:

1. **Presentation Layer (`app.py`)**: Streamlit UI only. Never executes SQL. Stores the JWT in `st.session_state["jwt_token"]` and validates it on every page load, forcing logout if missing, invalid, or expired.
2. **Service Layer (`services/`)**: Input validation, password hashing, JWT issuance/validation, ownership authorization checks, financial calculations, analytics, reporting, and recurring transaction rules.
3. **Data-Access Layer (`repositories/` & `db.py`)**: SQLite connection management (`PRAGMA foreign_keys = ON`) and parameterized SQL queries. Every user-owned query filters by `user_id`.

---

## Clean-Machine Setup (Windows PowerShell)

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Set a custom JWT secret for local runs
$env:JWT_SECRET = "your-local-32-char-or-longer-secret-key"

# 4. Seed the fictional demo accounts into the application database (finance.db)
python demo/seed_demo.py

# 5. Launch the Streamlit application
streamlit run app.py
```

### Running Automated Tests

Tests use isolated in-memory and temporary SQLite databases and never touch `finance.db`.

```powershell
pytest -v
```

### Demonstrating a Failing CI Test

`tests/test_ci_demo_fail.py` contains one deliberately failing test that is skipped by default. To trigger it for a CI failure demonstration:

```powershell
$env:DEMO_CI_FAIL = "1"
pytest -v
```

Remove or unset `DEMO_CI_FAIL` to return to a clean passing run.

---

## Demonstration Accounts

Seeded into `finance.db` by `python demo/seed_demo.py` (safe to re-run without affecting other registered users) with clearly fictional multi-month data:

| Username | Password | Highlights |
|---|---|---|
| `demo_ali` | `AliDemo@123` | 4 months (Sep–Dec 2026), custom `Hostel Rent` category, overspent `Food` monthly budget |
| `demo_sara` | `SaraDemo@123` | 4 months (Sep–Dec 2026), custom `Freelance` category, overspent `Shopping` monthly budget |

---

## Domain Rules & Security Specifications

### JWT Authentication (`services/auth_service.py`)
- **Algorithm**: `HS256` (PyJWT).
- **Secret**: Read from `JWT_SECRET` environment variable (falls back to a local dev-only key when unset).
- **Claims**:
  - `sub`: User ID as a string (`str(user_id)`).
  - `username`: Authenticated username.
  - `iat`: Issued-at Unix timestamp.
  - `exp`: Expiration Unix timestamp (default TTL: 3600 seconds / 1 hour).
- **Passwords**: Hashed using `hashlib.pbkdf2_hmac("sha256", ...)` with 100,000 iterations and a random 16-byte salt per password.

### Savings Definition (`services/analytics_service.py`)
- For any selected day, month, custom date range, or overall view:
  - `net_balance = total_income - total_expenses`
  - `savings = total_income - total_expenses`

### Budget Rules (`services/budget_service.py`)
- **Periods**:
  - `weekly`: Monday through Sunday of the reference date's week.
  - `monthly`: 1st through the last calendar day of the reference date's month.
- **Scope**: Overall (`category_id IS NULL`) or per user-owned category, with an optional `savings_target >= 0`.
- **Utilization & Warnings**:
  - `remaining = allocated - spent`
  - When `allocated > 0`: `utilization_pct = (spent / allocated) * 100`. A warning triggers when `spent >= allocated` (`at_limit` at 100%, `exceeded` above 100%).
  - When `allocated == 0`: handled safely without division by zero (`utilization_pct = 0.0` if `spent == 0`, or `None` with an overrun warning if `spent > 0`).

### Recurring Transaction Rules (`services/recurring_service.py`)
- **Supported frequencies**: `weekly` and `monthly`, paired with a `next_due_date` (`YYYY-MM-DD`).
- **Expected occurrences calculation**:
  - Starting from `next_due_date` while `occurrence_date <= until_date` (bounded by a max count):
  - `weekly`: advance by 7 calendar days per step.
  - `monthly`: advance by 1 calendar month per step, clamping the day of month to the last valid day of the target month (e.g., `2026-01-31` -> `2026-02-28` -> `2026-03-31`).
- **Posting due occurrences**: Converts each due occurrence up to a given date into a real persisted transaction and advances `next_due_date` to the first occurrence after that date.
