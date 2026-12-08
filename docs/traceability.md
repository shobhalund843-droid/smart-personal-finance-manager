# Requirements Traceability Matrix

This document maps every Functional Requirement (**FR-01** to **FR-11**) and Non-Functional Requirement (**NFR-01** to **NFR-08**) to its architectural element, implementation module(s), and automated test coverage.

## Functional Requirements

| ID | Requirement Summary | Design Element | Implementation Module(s) | Automated Test Coverage |
|---|---|---|---|---|
| **FR-01** | Account Management (register, login, logout, validation, unique username, PBKDF2 hashing) | Auth Service & User Repo | `services/auth_service.py`, `repositories/user_repo.py`, `app.py` | `tests/test_auth_unit.py::test_password_hashing_uses_salt_and_verifies`, `test_register_creates_user_and_default_categories_and_blocks_duplicates`, `test_register_rejects_invalid_inputs` |
| **FR-02** | JWT Authentication (`sub`, `username`, `iat`, `exp`, signature & expiry check) | Auth Service & Session Guard | `services/auth_service.py`, `app.py` | `tests/test_auth_unit.py::test_jwt_claims_and_validation`, `test_jwt_rejects_missing_malformed_expired_and_invalid_signature` |
| **FR-03** | Transaction Management (CRUD income/expense, amount > 0, date, category) | Transaction Service & Repo | `services/transaction_service.py`, `repositories/transaction_repo.py`, `db.py` | `tests/test_transactions_and_budgets_unit.py`, `tests/test_integration.py::test_register_login_jwt_and_protected_transaction_workflow` |
| **FR-04** | Category Management (default + custom categories, ownership & uniqueness) | Category Service & Repo | `services/category_service.py`, `repositories/category_repo.py`, `db.py` | `tests/test_auth_unit.py::test_register_creates_user_and_default_categories_and_blocks_duplicates`, `tests/test_integration.py::test_cross_user_isolation_user_a_cannot_access_or_export_user_b` |
| **FR-05** | Budget Management (weekly/monthly, overall/category, optional savings target, delete) | Budget Service & Repo | `services/budget_service.py`, `repositories/budget_repo.py`, `db.py` | `tests/test_integration.py::test_budget_warnings_and_reports_reflect_persisted_data` |
| **FR-06** | Financial Calculations (income, expenses, net balance, savings for day/month/custom) | Analytics Service | `services/analytics_service.py` | `tests/test_analytics_unit.py::test_compute_totals_empty_normal_and_boundary`, `test_date_range_filtering_on_persisted_transactions` |
| **FR-07** | Budget Monitoring (utilization %, remaining, overrun warnings, safe zero budget) | Budget Service | `services/budget_service.py` | `tests/test_transactions_and_budgets_unit.py::test_budget_utilization_below_at_over_and_zero`, `tests/test_integration.py::test_budget_warnings_and_reports_reflect_persisted_data` |
| **FR-08** | Spending Analytics (category-wise breakdown, weekly/monthly summaries, trends) | Analytics Service & Dashboard | `services/analytics_service.py`, `app.py` | `tests/test_analytics_unit.py::test_category_aggregation_and_period_summaries` |
| **FR-09** | Recurring Transactions (weekly/monthly frequency, next due date, expected occurrences) | Recurring Service & Repo | `services/recurring_service.py`, `repositories/recurring_repo.py`, `db.py`, `app.py` | `tests/test_recurring_unit.py` |
| **FR-10** | Multi-user Dashboard (Streamlit pages protected by backend authorization) | Presentation + Auth Guard | `app.py`, `services/auth_service.py` | `tests/test_integration.py::test_register_login_jwt_and_protected_transaction_workflow`, `test_cross_user_isolation_user_a_cannot_access_or_export_user_b` |
| **FR-11** | Data Export & Reports (CSV and summary report filtered to authenticated user) | Report Service | `services/report_service.py`, `app.py` | `tests/test_integration.py::test_budget_warnings_and_reports_reflect_persisted_data`, `test_cross_user_isolation_user_a_cannot_access_or_export_user_b` |

## Non-Functional Requirements

| ID | Requirement Summary | Design Element | Implementation Module(s) | Automated Test Coverage |
|---|---|---|---|---|
| **NFR-01** | Usability (clear workflows & currency formatting in Rs.) | Streamlit Presentation Layer | `app.py` | Headless `AppTest` smoke check + manual walkthrough via seeded demo accounts |
| **NFR-02** | Maintainability (separation of UI, business logic, SQL persistence) | Layered Architecture | `app.py`, `services/`, `repositories/`, `db.py` | Structural separation verified across all modules |
| **NFR-03** | Modularity (separate auth, transactions, budgets, analytics, reports, recurring) | Domain Service Modules | `services/*.py`, `repositories/*.py` | Dedicated unit test modules per domain |
| **NFR-04** | Reliability (validate amounts, dates, categories, boundary values, zero budget) | Service Validators & DB CHECKs | `services/transaction_service.py`, `services/budget_service.py`, `db.py` | `tests/test_transactions_and_budgets_unit.py`, `tests/test_analytics_unit.py` |
| **NFR-05** | Data Integrity (FK constraints, CHECK > 0, derived from persisted records) | SQLite Schema (`PRAGMA foreign_keys=ON`) | `db.py`, `repositories/*.py` | `tests/test_integration.py::test_budget_warnings_and_reports_reflect_persisted_data` |
| **NFR-06** | Portability (local setup instructions & isolated test configuration) | Clean-Machine Docs & CI | `README.md`, `requirements.txt`, `.github/workflows/ci.yml`, `tests/conftest.py` | GitHub Actions `ci.yml` on `ubuntu-latest` + local Windows run |
| **NFR-07** | Traceability (requirements mapped to design, modules, and tests) | Traceability Documentation | `docs/traceability.md` | Cross-referenced with `pytest -v` output |
| **NFR-08** | Privacy (no cross-user data leakage in queries, exports, dashboards, or errors) | Ownership Filtering (`user_id`) | `repositories/*.py`, `services/*.py` | `tests/test_integration.py::test_cross_user_isolation_user_a_cannot_access_or_export_user_b` |
