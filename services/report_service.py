"""CSV export and text summary report service."""

import csv
import io
import sqlite3
from typing import Optional

from services import analytics_service, auth_service, budget_service, transaction_service


def export_transactions_csv(
    conn: sqlite3.Connection,
    token: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> str:
    """Export only the authenticated user's filtered transactions to CSV."""
    rows = transaction_service.list_transactions(
        conn, token, start_date=start_date, end_date=end_date
    )
    buffer = io.StringIO()
    fieldnames = ["id", "date", "type", "category", "amount", "description"]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for tx in rows:
        writer.writerow(
            {
                "id": tx["id"],
                "date": tx["date"],
                "type": tx["type"],
                "category": tx["category_name"],
                "amount": f"{float(tx['amount']):.2f}",
                "description": tx["description"],
            }
        )
    return buffer.getvalue()


def generate_period_report(
    conn: sqlite3.Connection,
    token: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    reference_date: Optional[str] = None,
) -> dict:
    """Generate a structured and readable financial report for the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    summary = analytics_service.get_financial_summary(
        conn, token, start_date=start_date, end_date=end_date
    )
    categories = analytics_service.get_category_breakdown(
        conn, token, start_date=start_date, end_date=end_date, tx_type="expense"
    )
    budgets = budget_service.list_budgets_with_status(
        conn, token, reference_date=reference_date or end_date
    )
    transactions = transaction_service.list_transactions(
        conn, token, start_date=start_date, end_date=end_date
    )

    period_label = (
        f"{start_date or 'Beginning'} to {end_date or 'Present'}"
    )
    lines = [
        f"Personal Finance Report - User: {claims['username']}",
        f"Period: {period_label}",
        "=" * 52,
        f"Total Income   : Rs. {summary['total_income']:,.2f}",
        f"Total Expenses : Rs. {summary['total_expenses']:,.2f}",
        f"Net Balance    : Rs. {summary['net_balance']:,.2f}",
        f"Savings        : Rs. {summary['savings']:,.2f}",
        f"Transactions   : {summary['transaction_count']}",
        "",
        "Category Breakdown (Expenses):",
    ]
    if categories:
        for cat in categories:
            lines.append(
                f"  - {cat['category']}: Rs. {cat['total']:,.2f} ({cat['share_pct']:.1f}%)"
            )
    else:
        lines.append("  No expense transactions in this period.")

    lines.append("")
    lines.append("Budget Status:")
    if budgets:
        for b in budgets:
            util = (
                f"{b['utilization_pct']:.1f}%"
                if b["utilization_pct"] is not None
                else "N/A (Zero Budget)"
            )
            warn_tag = " [WARNING]" if b["warning"] else ""
            lines.append(
                f"  - {b['scope_label']} ({b['period_type']}): "
                f"Rs. {b['spent']:,.2f} / Rs. {b['allocated']:,.2f} "
                f"({util}, Remaining: Rs. {b['remaining']:,.2f}){warn_tag}"
            )
    else:
        lines.append("  No budgets configured.")

    return {
        "username": claims["username"],
        "period_start": start_date,
        "period_end": end_date,
        "summary": summary,
        "category_breakdown": categories,
        "budgets": budgets,
        "transactions": transactions,
        "text_report": "\n".join(lines),
    }
