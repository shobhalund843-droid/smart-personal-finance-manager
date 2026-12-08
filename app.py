"""Streamlit presentation layer for the Smart Personal Finance & Expense Manager."""

import html
import os
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

import db
from services import (
    analytics_service,
    auth_service,
    budget_service,
    category_service,
    recurring_service,
    report_service,
    transaction_service,
)
from services.exceptions import AuthError, ServiceError


st.set_page_config(
    page_title="Smart Personal Finance Manager",
    page_icon="Rs",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_css() -> None:
    """Inject modern fintech styling that adapts cleanly to dark and light themes."""
    st.markdown(
        """
        <style>
        /* Layout & typography */
        .block-container {
            padding-top: 1.75rem;
            padding-bottom: 2.5rem;
            max-width: 1280px;
        }
        h1, h2, h3 {
            letter-spacing: -0.02em;
        }

        /* Hero / page header */
        .pf-page-header {
            background: linear-gradient(135deg, rgba(20, 184, 166, 0.14), rgba(99, 102, 241, 0.10));
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 16px;
            padding: 1.15rem 1.4rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 24px rgba(2, 6, 23, 0.10);
        }
        .pf-page-header-eyebrow {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #14B8A6;
            margin-bottom: 0.25rem;
        }
        .pf-page-header-title {
            font-size: 1.55rem;
            font-weight: 700;
            margin: 0;
            line-height: 1.25;
        }
        .pf-page-header-sub {
            font-size: 0.9rem;
            opacity: 0.78;
            margin-top: 0.25rem;
        }

        /* Auth welcome banner */
        .pf-auth-hero {
            background: linear-gradient(135deg, rgba(20, 184, 166, 0.18), rgba(99, 102, 241, 0.14));
            border: 1px solid rgba(20, 184, 166, 0.30);
            border-radius: 18px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 12px 30px rgba(2, 6, 23, 0.14);
        }
        .pf-auth-badge {
            display: inline-block;
            background: rgba(20, 184, 166, 0.18);
            color: #14B8A6;
            border: 1px solid rgba(20, 184, 166, 0.35);
            border-radius: 999px;
            padding: 0.2rem 0.75rem;
            font-size: 0.75rem;
            font-weight: 600;
            margin-bottom: 0.6rem;
        }

        /* KPI metric cards */
        .pf-kpi-card {
            background: var(--secondary-background-color);
            border: 1px solid rgba(148, 163, 184, 0.20);
            border-radius: 16px;
            padding: 1.1rem 1.2rem;
            box-shadow: 0 8px 24px rgba(2, 6, 23, 0.12);
            position: relative;
            overflow: hidden;
            margin-bottom: 0.75rem;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }
        .pf-kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 12px 28px rgba(2, 6, 23, 0.18);
        }
        .pf-kpi-card::before {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            border-radius: 16px 16px 0 0;
        }
        .pf-kpi-income::before { background: linear-gradient(90deg, #10B981, #34D399); }
        .pf-kpi-expense::before { background: linear-gradient(90deg, #EF4444, #F87171); }
        .pf-kpi-balance::before { background: linear-gradient(90deg, #6366F1, #818CF8); }
        .pf-kpi-savings::before { background: linear-gradient(90deg, #14B8A6, #2DD4BF); }

        .pf-kpi-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.55rem;
        }
        .pf-kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            opacity: 0.74;
        }
        .pf-kpi-icon {
            width: 32px;
            height: 32px;
            border-radius: 10px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.95rem;
            font-weight: 700;
        }
        .pf-kpi-income .pf-kpi-icon {
            background: rgba(16, 185, 129, 0.16);
            color: #10B981;
        }
        .pf-kpi-expense .pf-kpi-icon {
            background: rgba(239, 68, 68, 0.16);
            color: #EF4444;
        }
        .pf-kpi-balance .pf-kpi-icon {
            background: rgba(99, 102, 241, 0.16);
            color: #818CF8;
        }
        .pf-kpi-savings .pf-kpi-icon {
            background: rgba(20, 184, 166, 0.16);
            color: #14B8A6;
        }
        .pf-kpi-value {
            font-size: 1.45rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
            margin-bottom: 0.25rem;
        }
        .pf-kpi-income .pf-kpi-value { color: #10B981; }
        .pf-kpi-expense .pf-kpi-value { color: #EF4444; }
        .pf-kpi-sub {
            font-size: 0.76rem;
            opacity: 0.68;
        }

        /* Sidebar user badge */
        .pf-sidebar-user {
            background: rgba(20, 184, 166, 0.12);
            border: 1px solid rgba(20, 184, 166, 0.28);
            border-radius: 14px;
            padding: 0.75rem 0.9rem;
            margin: 0.5rem 0 0.9rem 0;
            display: flex;
            align-items: center;
            gap: 0.7rem;
        }
        .pf-avatar {
            width: 36px;
            height: 36px;
            border-radius: 50%;
            background: linear-gradient(135deg, #14B8A6, #6366F1);
            color: #FFFFFF;
            font-weight: 700;
            font-size: 0.95rem;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        .pf-user-meta {
            min-width: 0;
        }
        .pf-user-name {
            font-weight: 700;
            font-size: 0.92rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .pf-user-status {
            font-size: 0.72rem;
            color: #10B981;
            font-weight: 600;
        }

        /* Status & category pills */
        .pf-pill {
            display: inline-block;
            padding: 0.18rem 0.6rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }
        .pf-pill-ok {
            background: rgba(16, 185, 129, 0.16);
            color: #10B981;
            border: 1px solid rgba(16, 185, 129, 0.30);
        }
        .pf-pill-warn {
            background: rgba(245, 158, 11, 0.16);
            color: #F59E0B;
            border: 1px solid rgba(245, 158, 11, 0.32);
        }
        .pf-pill-danger {
            background: rgba(239, 68, 68, 0.16);
            color: #EF4444;
            border: 1px solid rgba(239, 68, 68, 0.32);
        }
        .pf-pill-neutral {
            background: rgba(148, 163, 184, 0.16);
            border: 1px solid rgba(148, 163, 184, 0.28);
        }

        /* Polish native Streamlit containers, buttons, tabs */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 14px !important;
            border-color: rgba(148, 163, 184, 0.22) !important;
            box-shadow: 0 4px 16px rgba(2, 6, 23, 0.08);
        }
        .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
            border-radius: 10px !important;
            font-weight: 600 !important;
        }
        div[data-testid="stSidebar"] div[role="radiogroup"] label {
            padding: 0.35rem 0.5rem;
            border-radius: 10px;
            margin-bottom: 0.15rem;
        }
        div[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
            background: rgba(20, 184, 166, 0.10);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a consistent fintech banner header for a page."""
    st.markdown(
        f"""
        <div class="pf-page-header">
            <div class="pf-page-header-eyebrow">{html.escape(eyebrow)}</div>
            <div class="pf-page-header-title">{html.escape(title)}</div>
            <div class="pf-page-header-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_kpi_card(
    variant: str, label: str, value: str, icon: str, subtitle: str
) -> None:
    """Render a rounded fintech metric card with icon and soft shadow."""
    st.markdown(
        f"""
        <div class="pf-kpi-card pf-kpi-{html.escape(variant)}">
            <div class="pf-kpi-top">
                <span class="pf-kpi-label">{html.escape(label)}</span>
                <span class="pf-kpi-icon">{html.escape(icon)}</span>
            </div>
            <div class="pf-kpi-value">{html.escape(value)}</div>
            <div class="pf-kpi-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _get_db_connection(db_path: str):
    """Open and initialize the application SQLite database connection."""
    conn = db.get_connection(db_path)
    db.init_db(conn)
    return conn


def _logout(reason: str = "") -> None:
    """Clear authentication state and force logout."""
    st.session_state.pop("jwt_token", None)
    st.session_state.pop("current_user", None)
    if reason:
        st.session_state["auth_notice"] = reason


def _format_rs(amount: float) -> str:
    """Format monetary values in Pakistani Rupees."""
    return f"Rs. {amount:,.2f}"


def _render_auth_page(conn) -> None:
    """Render login and registration tabs when unauthenticated."""
    st.markdown(
        """
        <div class="pf-auth-hero">
            <span class="pf-auth-badge">JWT Protected &bull; Local SQLite &bull; Rs.</span>
            <h1 style="margin:0 0 0.35rem 0; font-size:1.9rem;">
                Smart Personal Finance &amp; Expense Management
            </h1>
            <p style="margin:0; opacity:0.82; font-size:0.98rem;">
                Track income, expenses, budgets, savings, recurring bills, and spending analytics in one place.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    notice = st.session_state.pop("auth_notice", None)
    if notice:
        st.warning(notice)

    left_col, right_col = st.columns([1.35, 1])
    with left_col:
        with st.container(border=True):
            login_tab, register_tab = st.tabs(["Login", "Register"])

            with login_tab:
                with st.form("login_form"):
                    username = st.text_input("Username", placeholder="e.g. demo_ali")
                    password = st.text_input(
                        "Password", type="password", placeholder="Enter your password"
                    )
                    submitted = st.form_submit_button(
                        "Log In", type="primary", width="stretch"
                    )
                    if submitted:
                        try:
                            result = auth_service.login_user(conn, username, password)
                            st.session_state["jwt_token"] = result["token"]
                            st.session_state["current_user"] = result["user"]
                            st.rerun()
                        except ServiceError as exc:
                            st.error(str(exc))

            with register_tab:
                with st.form("register_form"):
                    new_username = st.text_input(
                        "Choose Username",
                        help="3-50 characters: letters, numbers, underscores, dots, or hyphens.",
                    )
                    new_password = st.text_input(
                        "Choose Password",
                        type="password",
                        help="Minimum 6 characters.",
                    )
                    confirm_password = st.text_input(
                        "Confirm Password", type="password"
                    )
                    submitted = st.form_submit_button(
                        "Create Account", type="primary", width="stretch"
                    )
                    if submitted:
                        if new_password != confirm_password:
                            st.error("Passwords do not match.")
                        else:
                            try:
                                auth_service.register_user(
                                    conn, new_username, new_password
                                )
                                st.success(
                                    "Account created with default categories! Please log in."
                                )
                            except ServiceError as exc:
                                st.error(str(exc))

    with right_col:
        with st.container(border=True):
            st.subheader("What's Inside")
            st.markdown(
                """
                - **Real-time KPIs**: Income, expenses, net balance & savings in **Rs.**
                - **Smart Budgets**: Weekly or monthly limits with live overrun alerts.
                - **Visual Analytics**: Interactive category donut & income/expense trend charts.
                - **Data Isolation**: Strict per-user JWT authorization on every action.
                - **Reports & Exports**: Period CSV exports and summary reports.
                """
            )


def _period_filter_controls(key_prefix: str):
    """Render Day / Month / Custom / All Time period selector and return (start, end)."""
    with st.container(border=True):
        mode = st.radio(
            "Period Selection",
            ["Selected Month", "Selected Day", "Custom Period", "All Time"],
            horizontal=True,
            key=f"{key_prefix}_mode",
        )
        today = date.today()
        if mode == "Selected Day":
            chosen = st.date_input("Day", value=today, key=f"{key_prefix}_day")
            d_str = chosen.isoformat()
            return d_str, d_str
        if mode == "Selected Month":
            col1, col2 = st.columns(2)
            with col1:
                year = st.number_input(
                    "Year",
                    min_value=2000,
                    max_value=2100,
                    value=today.year,
                    step=1,
                    key=f"{key_prefix}_year",
                )
            with col2:
                month = st.selectbox(
                    "Month",
                    list(range(1, 13)),
                    index=today.month - 1,
                    key=f"{key_prefix}_month",
                )
            ref = date(int(year), int(month), 1).isoformat()
            return budget_service.get_period_bounds("monthly", ref)
        if mode == "Custom Period":
            col1, col2 = st.columns(2)
            with col1:
                start = st.date_input(
                    "Start Date",
                    value=today.replace(day=1),
                    key=f"{key_prefix}_start",
                )
            with col2:
                end = st.date_input("End Date", value=today, key=f"{key_prefix}_end")
            return start.isoformat(), end.isoformat()
    return None, None


def _render_dashboard_page(conn, token: str) -> None:
    """Render financial KPIs, budget alerts, category charts, and spending trends."""
    _render_page_header(
        "Overview & Insights",
        "Dashboard & Spending Analytics",
        "Monitor cash flow, category distribution, budget health, and savings performance.",
    )
    start_date, end_date = _period_filter_controls("dash")

    try:
        summary = analytics_service.get_financial_summary(
            conn, token, start_date=start_date, end_date=end_date
        )
        cat_rows = analytics_service.get_category_breakdown(
            conn, token, start_date=start_date, end_date=end_date, tx_type="expense"
        )
        ref_for_budgets = end_date or date.today().isoformat()
        budgets = budget_service.list_budgets_with_status(
            conn, token, reference_date=ref_for_budgets
        )
    except AuthError as exc:
        _logout(str(exc))
        st.rerun()
        return
    except ServiceError as exc:
        st.error(str(exc))
        return

    period_caption = (
        f"{start_date} to {end_date}" if start_date and end_date else "All recorded dates"
    )
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _render_kpi_card(
            "income",
            "Total Income",
            _format_rs(summary["total_income"]),
            "↗",
            period_caption,
        )
    with c2:
        _render_kpi_card(
            "expense",
            "Total Expenses",
            _format_rs(summary["total_expenses"]),
            "↘",
            f"{summary['transaction_count']} transaction(s)",
        )
    with c3:
        _render_kpi_card(
            "balance",
            "Net Balance",
            _format_rs(summary["net_balance"]),
            "⚖",
            "Cash flow position",
        )
    with c4:
        _render_kpi_card(
            "savings",
            "Savings",
            _format_rs(summary["savings"]),
            "✦",
            "Income minus expenses",
        )

    warnings = [b for b in budgets if b["warning"]]
    if warnings:
        with st.container(border=True):
            st.subheader("Budget Alerts")
            for b in warnings:
                st.warning(
                    f"**{b['scope_label']}** ({b['period_type']} | "
                    f"{b['period_start']} to {b['period_end']}): {b['warning_message']}"
                )

    fintech_palette = [
        "#14B8A6",
        "#6366F1",
        "#F59E0B",
        "#EC4899",
        "#3B82F6",
        "#10B981",
        "#8B5CF6",
        "#EF4444",
    ]

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Category-wise Spending")
            if cat_rows:
                cat_df = pd.DataFrame(cat_rows)
                donut = (
                    alt.Chart(cat_df)
                    .mark_arc(innerRadius=58, outerRadius=110, cornerRadius=5)
                    .encode(
                        theta=alt.Theta(field="total", type="quantitative"),
                        color=alt.Color(
                            field="category",
                            type="nominal",
                            scale=alt.Scale(range=fintech_palette),
                            legend=alt.Legend(title="Category", orient="bottom"),
                        ),
                        tooltip=[
                            alt.Tooltip("category:N", title="Category"),
                            alt.Tooltip("total:Q", title="Spent (Rs.)", format=",.2f"),
                            alt.Tooltip("share_pct:Q", title="Share (%)", format=".1f"),
                        ],
                    )
                    .properties(
                        title=alt.TitleParams(
                            "Expense Share by Category",
                            anchor="start",
                            fontSize=14,
                        ),
                        height=300,
                    )
                    .configure(background="transparent")
                    .configure_view(strokeWidth=0)
                )
                st.altair_chart(donut, width="stretch")
                st.dataframe(
                    cat_df.rename(
                        columns={
                            "category": "Category",
                            "total": "Spent (Rs.)",
                            "share_pct": "Share (%)",
                        }
                    ),
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.info("No expense transactions found for the selected period.")

    with right:
        with st.container(border=True):
            st.subheader("Spending Trends & Period Summaries")
            granularity = st.selectbox(
                "Summary Granularity",
                ["monthly", "weekly", "daily"],
                index=0,
            )
            trend_rows = analytics_service.get_spending_trend(
                conn,
                token,
                granularity=granularity,
                start_date=start_date,
                end_date=end_date,
            )
            if trend_rows:
                trend_df = pd.DataFrame(trend_rows)
                melted = trend_df.melt(
                    id_vars=["period"],
                    value_vars=["income", "expenses"],
                    var_name="Series",
                    value_name="Amount",
                )
                melted["Series"] = melted["Series"].map(
                    {"income": "Income", "expenses": "Expenses"}
                )
                trend_chart = (
                    alt.Chart(melted)
                    .mark_line(point=alt.OverlayMarkDef(size=65), strokeWidth=3)
                    .encode(
                        x=alt.X("period:N", title="Period", axis=alt.Axis(labelAngle=-25)),
                        y=alt.Y("Amount:Q", title="Amount (Rs.)"),
                        color=alt.Color(
                            "Series:N",
                            scale=alt.Scale(
                                domain=["Income", "Expenses"],
                                range=["#10B981", "#EF4444"],
                            ),
                            legend=alt.Legend(title="", orient="bottom"),
                        ),
                        tooltip=[
                            alt.Tooltip("period:N", title="Period"),
                            alt.Tooltip("Series:N", title="Type"),
                            alt.Tooltip("Amount:Q", title="Amount (Rs.)", format=",.2f"),
                        ],
                    )
                    .properties(
                        title=alt.TitleParams(
                            f"Income vs. Expenses ({granularity.title()})",
                            anchor="start",
                            fontSize=14,
                        ),
                        height=250,
                    )
                    .configure(background="transparent")
                    .configure_axis(gridColor="rgba(148, 163, 184, 0.16)")
                    .configure_view(strokeWidth=0)
                )
                st.altair_chart(trend_chart, width="stretch")
                st.dataframe(
                    trend_df.rename(
                        columns={
                            "period": "Period",
                            "income": "Income (Rs.)",
                            "expenses": "Expenses (Rs.)",
                            "net": "Net (Rs.)",
                            "savings": "Savings (Rs.)",
                        }
                    ),
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.info("No transactions to plot for the selected period.")


def _render_transactions_page(conn, token: str) -> None:
    """Render add, filter, edit, and delete transaction workflows."""
    _render_page_header(
        "Ledger",
        "Transactions",
        "Record, filter, update, or remove your income and expense entries.",
    )
    categories = category_service.list_categories(conn, token)
    cat_by_name = {c["name"]: c["id"] for c in categories}
    cat_names = list(cat_by_name.keys())

    with st.expander("Add New Transaction", expanded=True):
        with st.form("add_tx_form", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                tx_type = st.selectbox("Type", ["expense", "income"])
            with col2:
                cat_name = st.selectbox("Category", cat_names)
            with col3:
                amount = st.number_input("Amount (Rs.)", min_value=0.01, step=50.0)
            col4, col5 = st.columns([1, 2])
            with col4:
                tx_date = st.date_input("Date", value=date.today())
            with col5:
                description = st.text_input("Description (optional)")

            if st.form_submit_button("Save Transaction", type="primary"):
                try:
                    transaction_service.add_transaction(
                        conn,
                        token,
                        category_id=cat_by_name[cat_name],
                        tx_type=tx_type,
                        amount=amount,
                        date_str=tx_date.isoformat(),
                        description=description,
                    )
                    st.success("Transaction saved.")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

    with st.container(border=True):
        st.subheader("Filter & View Transactions")
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            use_dates = st.checkbox("Filter by date range", value=False)
        with f2:
            start_d = st.date_input(
                "From", value=date.today().replace(day=1), disabled=not use_dates
            )
        with f3:
            end_d = st.date_input("To", value=date.today(), disabled=not use_dates)
        with f4:
            type_filter = st.selectbox("Type Filter", ["All", "income", "expense"])

        txs = transaction_service.list_transactions(
            conn,
            token,
            start_date=start_d.isoformat() if use_dates else None,
            end_date=end_d.isoformat() if use_dates else None,
            tx_type=None if type_filter == "All" else type_filter,
        )

        if not txs:
            st.info("No transactions match the current filter.")
            return

        df = pd.DataFrame(txs)[
            ["id", "date", "type", "category_name", "amount", "description"]
        ].rename(
            columns={
                "id": "ID",
                "date": "Date",
                "type": "Type",
                "category_name": "Category",
                "amount": "Amount (Rs.)",
                "description": "Description",
            }
        )
        st.dataframe(df, width="stretch", hide_index=True)

    with st.container(border=True):
        st.subheader("Edit or Delete Transaction")
        tx_options = {
            f"#{t['id']} | {t['date']} | {t['type'].upper()} | {t['category_name']} | Rs. {t['amount']:,.2f}": t
            for t in txs
        }
        selected_label = st.selectbox("Select Transaction", list(tx_options.keys()))
        selected_tx = tx_options[selected_label]

        edit_col, del_col = st.columns([3, 1])
        with edit_col:
            with st.form("edit_tx_form"):
                e1, e2, e3 = st.columns(3)
                with e1:
                    new_type = st.selectbox(
                        "Type",
                        ["expense", "income"],
                        index=0 if selected_tx["type"] == "expense" else 1,
                    )
                with e2:
                    current_cat_idx = (
                        cat_names.index(selected_tx["category_name"])
                        if selected_tx["category_name"] in cat_names
                        else 0
                    )
                    new_cat = st.selectbox("Category", cat_names, index=current_cat_idx)
                with e3:
                    new_amount = st.number_input(
                        "Amount (Rs.)",
                        min_value=0.01,
                        value=float(selected_tx["amount"]),
                        step=50.0,
                    )
                e4, e5 = st.columns([1, 2])
                with e4:
                    new_date = st.date_input(
                        "Date", value=date.fromisoformat(selected_tx["date"])
                    )
                with e5:
                    new_desc = st.text_input(
                        "Description", value=selected_tx["description"]
                    )
                if st.form_submit_button("Update Transaction", type="primary"):
                    try:
                        transaction_service.update_transaction(
                            conn,
                            token,
                            tx_id=selected_tx["id"],
                            category_id=cat_by_name[new_cat],
                            tx_type=new_type,
                            amount=new_amount,
                            date_str=new_date.isoformat(),
                            description=new_desc,
                        )
                        st.success("Transaction updated.")
                        st.rerun()
                    except ServiceError as exc:
                        st.error(str(exc))

        with del_col:
            st.write("")
            st.write("")
            if st.button("Delete Selected", type="secondary", width="stretch"):
                try:
                    transaction_service.delete_transaction(conn, token, selected_tx["id"])
                    st.success("Transaction deleted.")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))


def _render_categories_page(conn, token: str) -> None:
    """Render user category management."""
    _render_page_header(
        "Organization",
        "Categories",
        "Manage your personal income and expense categories.",
    )
    with st.container(border=True):
        with st.form("add_category_form", clear_on_submit=True):
            col1, col2 = st.columns([3, 1])
            with col1:
                cat_name = st.text_input("New Category Name", placeholder="e.g. Healthcare")
            with col2:
                st.write("")
                st.write("")
                submitted = st.form_submit_button(
                    "Add Category", type="primary", width="stretch"
                )
            if submitted:
                try:
                    category_service.add_category(conn, token, cat_name)
                    st.success(f"Category '{cat_name.strip()}' added.")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

    categories = category_service.list_categories(conn, token)
    st.subheader(f"Your Categories ({len(categories)})")
    cols = st.columns(2)
    for idx, cat in enumerate(categories):
        with cols[idx % 2]:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                c1.markdown(
                    f"**{html.escape(cat['name'])}**  \n"
                    f"<span class='pf-pill pf-pill-neutral'>ID #{cat['id']}</span>",
                    unsafe_allow_html=True,
                )
                if c2.button("Delete", key=f"del_cat_{cat['id']}", width="stretch"):
                    try:
                        category_service.delete_category(conn, token, cat["id"])
                        st.success(f"Deleted category '{cat['name']}'.")
                        st.rerun()
                    except ServiceError as exc:
                        st.error(str(exc))


def _render_budgets_page(conn, token: str) -> None:
    """Render budget creation, monitoring, utilization, and deletion."""
    _render_page_header(
        "Controls & Targets",
        "Budgets & Utilization Monitoring",
        "Set weekly or monthly spending limits and get early warnings as spending rises.",
    )
    categories = category_service.list_categories(conn, token)
    scope_options = {"Overall (All Categories)": None}
    for c in categories:
        scope_options[c["name"]] = c["id"]

    with st.expander("Create Budget", expanded=True):
        with st.form("create_budget_form", clear_on_submit=True):
            b1, b2, b3, b4 = st.columns(4)
            with b1:
                period_type = st.selectbox("Period", ["monthly", "weekly"])
            with b2:
                scope_label = st.selectbox("Scope", list(scope_options.keys()))
            with b3:
                amount = st.number_input("Allocated Budget (Rs.)", min_value=0.0, step=500.0)
            with b4:
                use_target = st.checkbox("Set Savings Target")
                savings_target = st.number_input(
                    "Savings Target (Rs.)",
                    min_value=0.0,
                    step=500.0,
                    disabled=not use_target,
                )

            if st.form_submit_button("Save Budget", type="primary"):
                try:
                    budget_service.create_budget(
                        conn,
                        token,
                        period_type=period_type,
                        amount=amount,
                        category_id=scope_options[scope_label],
                        savings_target=savings_target if use_target else None,
                    )
                    st.success("Budget created.")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

    ref_date = st.date_input(
        "Evaluate Budgets for Period Containing Date",
        value=date.today(),
    )
    budgets = budget_service.list_budgets_with_status(
        conn, token, reference_date=ref_date.isoformat()
    )

    if not budgets:
        st.info("No budgets configured yet.")
        return

    for b in budgets:
        pill_cls = (
            "pf-pill-danger"
            if b["status"] == "exceeded"
            else ("pf-pill-warn" if b["status"] == "at_limit" else "pf-pill-ok")
        )
        status_label = b["status"].replace("_", " ").title()
        with st.container(border=True):
            top1, top2, top3, top4, top5 = st.columns([2.2, 1.4, 1.4, 1.4, 1])
            top1.markdown(
                f"**{html.escape(b['scope_label'])}** ({html.escape(b['period_type'].title())}) "
                f"<span class='pf-pill {pill_cls}'>{html.escape(status_label)}</span><br>"
                f"<span style='font-size:0.82rem;opacity:0.75;'>{b['period_start']} to {b['period_end']}</span>",
                unsafe_allow_html=True,
            )
            top2.metric("Allocated", _format_rs(b["allocated"]))
            top3.metric("Spent", _format_rs(b["spent"]))
            top4.metric("Remaining", _format_rs(b["remaining"]))
            if top5.button("Delete", key=f"del_budget_{b['id']}", width="stretch"):
                try:
                    budget_service.delete_budget(conn, token, b["id"])
                    st.success("Budget deleted.")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

            if b["utilization_pct"] is None:
                st.progress(1.0)
                st.caption("Utilization: N/A (Zero budget exceeded)")
            else:
                st.progress(min(b["utilization_pct"] / 100.0, 1.0))
                st.caption(f"Utilization: {b['utilization_pct']:.1f}%")

            if b["savings_target"] is not None:
                st.caption(f"Optional Savings Target: {_format_rs(b['savings_target'])}")
            if b["warning"]:
                st.warning(b["warning_message"])


def _render_export_page(conn, token: str) -> None:
    """Render period selection and CSV / text report downloads."""
    _render_page_header(
        "Statements",
        "Export & Financial Reports",
        "Download period-filtered CSV ledgers and formatted Rs. summary reports.",
    )
    start_date, end_date = _period_filter_controls("export")

    try:
        csv_data = report_service.export_transactions_csv(
            conn, token, start_date=start_date, end_date=end_date
        )
        report = report_service.generate_period_report(
            conn, token, start_date=start_date, end_date=end_date
        )
    except AuthError as exc:
        _logout(str(exc))
        st.rerun()
        return
    except ServiceError as exc:
        st.error(str(exc))
        return

    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            st.download_button(
                "Download Transactions CSV",
                data=csv_data,
                file_name="transactions_export.csv",
                mime="text/csv",
                type="primary",
                width="stretch",
            )
        with c2:
            st.download_button(
                "Download Summary Report (.txt)",
                data=report["text_report"],
                file_name="financial_report.txt",
                mime="text/plain",
                width="stretch",
            )

        st.subheader("Report Preview")
        st.code(report["text_report"], language="text")


def _render_recurring_page(conn, token: str) -> None:
    """Render recurring transaction definitions, expected occurrences, and due posting."""
    _render_page_header(
        "Automation",
        "Recurring Transactions",
        "Weekly (+7 days) and Monthly (+1 calendar month, month-end clamped) schedules.",
    )
    categories = category_service.list_categories(conn, token)
    cat_by_name = {c["name"]: c["id"] for c in categories}

    with st.expander("Add Recurring Transaction", expanded=True):
        with st.form("add_recurring_form", clear_on_submit=True):
            r1, r2, r3, r4 = st.columns(4)
            with r1:
                tx_type = st.selectbox("Type", ["expense", "income"], key="rec_type")
            with r2:
                cat_name = st.selectbox("Category", list(cat_by_name.keys()), key="rec_cat")
            with r3:
                amount = st.number_input("Amount (Rs.)", min_value=0.01, step=100.0, key="rec_amt")
            with r4:
                frequency = st.selectbox("Frequency", ["monthly", "weekly"], key="rec_freq")
            r5, r6 = st.columns([1, 2])
            with r5:
                next_due = st.date_input("Next Due Date", value=date.today(), key="rec_due")
            with r6:
                desc = st.text_input("Description (optional)", key="rec_desc")
            if st.form_submit_button("Save Recurring Rule", type="primary"):
                try:
                    recurring_service.create_recurring_transaction(
                        conn,
                        token,
                        category_id=cat_by_name[cat_name],
                        tx_type=tx_type,
                        amount=amount,
                        frequency=frequency,
                        next_due_date=next_due.isoformat(),
                        description=desc,
                    )
                    st.success("Recurring rule saved.")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

    p1, p2 = st.columns([2, 1])
    with p1:
        horizon = st.date_input(
            "Preview Expected Occurrences Until",
            value=date.today() + timedelta(days=60),
        )
    with p2:
        st.write("")
        st.write("")
        if st.button("Post Due Occurrences Up to Today", width="stretch"):
            try:
                created = recurring_service.post_due_occurrences(
                    conn, token, as_of_date=date.today().isoformat()
                )
                if created:
                    st.success(f"Posted {len(created)} due transaction(s).")
                else:
                    st.info("No recurring transactions are due on or before today.")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

    items = recurring_service.list_recurring_with_preview(
        conn, token, until_date=horizon.isoformat()
    )
    if not items:
        st.info("No recurring transactions configured.")
        return

    for item in items:
        type_pill = "pf-pill-ok" if item["type"] == "income" else "pf-pill-danger"
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([2.5, 1.5, 2, 1])
            c1.markdown(
                f"**{html.escape(item['category_name'])}** "
                f"<span class='pf-pill {type_pill}'>{html.escape(item['type'].upper())}</span><br>"
                f"<span style='font-size:0.86rem;opacity:0.78;'>{html.escape(item['description'] or 'No description')}</span>",
                unsafe_allow_html=True,
            )
            c2.metric("Amount", _format_rs(item["amount"]))
            c3.write(
                f"Frequency: **{item['frequency'].title()}**\n\n"
                f"Next due: `{item['next_due_date']}`"
            )
            if c4.button("Delete", key=f"del_rec_{item['id']}", width="stretch"):
                try:
                    recurring_service.delete_recurring_transaction(conn, token, item["id"])
                    st.success("Recurring rule deleted.")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

            occ = item["expected_occurrences"]
            if occ:
                st.caption("Expected occurrences: " + ", ".join(occ))
            else:
                st.caption("No expected occurrences before the selected preview date.")


def main() -> None:
    """Application entrypoint with per-page JWT validation."""
    inject_css()

    db_path = os.environ.get("FINANCE_DB_PATH", db.DEFAULT_DB_PATH)

    with st.sidebar:
        st.markdown(
            "<h2 style='margin-bottom:0.1rem;'>Finance Manager</h2>"
            "<p style='font-size:0.78rem;opacity:0.72;margin-top:0;'>Personal Wealth &amp; Budgets</p>",
            unsafe_allow_html=True,
        )

    conn = _get_db_connection(db_path)
    try:
        token = st.session_state.get("jwt_token")
        if not token:
            _render_auth_page(conn)
            return

        # Validate JWT signature, expiry, and user existence on every page load.
        try:
            claims = auth_service.authenticate_request(conn, token)
        except AuthError as exc:
            _logout(str(exc))
            _render_auth_page(conn)
            return

        with st.sidebar:
            uname = claims["username"]
            initial = html.escape(uname[0].upper()) if uname else "U"
            st.markdown(
                f"""
                <div class="pf-sidebar-user">
                    <div class="pf-avatar">{initial}</div>
                    <div class="pf-user-meta">
                        <div class="pf-user-name">{html.escape(uname)}</div>
                        <div class="pf-user-status">&bull; Active JWT Session</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            page = st.radio(
                "Navigation",
                [
                    "Dashboard & Analytics",
                    "Transactions",
                    "Categories",
                    "Budgets",
                    "Recurring",
                    "Export & Reports",
                ],
            )
            st.divider()
            if st.button("Log Out", width="stretch"):
                _logout("You have been logged out.")
                st.rerun()

        if page == "Dashboard & Analytics":
            _render_dashboard_page(conn, token)
        elif page == "Transactions":
            _render_transactions_page(conn, token)
        elif page == "Categories":
            _render_categories_page(conn, token)
        elif page == "Budgets":
            _render_budgets_page(conn, token)
        elif page == "Recurring":
            _render_recurring_page(conn, token)
        elif page == "Export & Reports":
            _render_export_page(conn, token)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
