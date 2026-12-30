"""
PDF Financial Summary Report Generator (ReportLab + Matplotlib).

Produces a clean, presentation-ready PDF report containing:
  - Reporting period, active profile, and synthetic/user data disclaimer
  - KPI summary table (Income, Consumption Expenses, Net Savings, Savings Rate)
  - Embedded Matplotlib charts (Income vs. Expense trend + Top Categories)
  - Major spending categories breakdown table
  - Budget vs. Actual performance summary table
  - Rule-based key financial insights
  - Clear calculation methodology notes
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Optional

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

import config
from src import analysis, budget, insights, visualizations


def _fmt_pdf_money(value: float) -> str:
    """Format currency using ISO code ('INR') so standard PDF Helvetica never renders tofu."""
    sign = "-" if value < 0 else ""
    return f"{sign}{config.CURRENCY_CODE} {abs(value):,.2f}"


def generate_pdf_report_bytes(
    transactions_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    profile_name: str,
    period_label: str = "Full Available Period",
    budget_month: Optional[str] = None,
    save_to_path: Optional[Path] = None,
) -> bytes:
    """Build a downloadable PDF financial summary report and return its bytes."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"SpendWise Analytics Report — {profile_name}",
        author="SpendWise Analytics",
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F172A")
    violet = colors.HexColor("#6D28D9")
    slate = colors.HexColor("#475569")
    light_bg = colors.HexColor("#F1F5F9")
    border_col = colors.HexColor("#CBD5E1")

    title_style = ParagraphStyle("SWTitle", parent=styles["Title"], fontSize=20, textColor=navy, spaceAfter=4, alignment=0)
    subtitle_style = ParagraphStyle("SWSub", parent=styles["Normal"], fontSize=10, textColor=violet, spaceAfter=10)
    h2_style = ParagraphStyle("SWH2", parent=styles["Heading2"], fontSize=12.5, textColor=navy, spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("SWBody", parent=styles["Normal"], fontSize=8.8, textColor=slate, leading=12.5)
    small_style = ParagraphStyle("SWSmall", parent=styles["Normal"], fontSize=7.6, textColor=colors.HexColor("#64748B"), leading=10.5)

    kpis = analysis.calculate_kpis(transactions_df)
    m_sum = analysis.monthly_summary(transactions_df)
    cat_sum = analysis.category_summary(transactions_df)
    perf_df = budget.evaluate_budget_performance(transactions_df, budgets_df, month=budget_month)
    ins_list = insights.generate_insights(transactions_df, budgets_df, profile_name=profile_name)

    story = []

    # --- Header ---
    story.append(Paragraph(f"{config.APP_NAME}", title_style))
    story.append(
        Paragraph(
            f"Personal Finance &amp; Expense Intelligence Report &nbsp;|&nbsp; "
            f"Profile: <b>{profile_name}</b> &nbsp;|&nbsp; Period: <b>{period_label}</b>",
            subtitle_style,
        )
    )
    sample_count = int(transactions_df["is_sample"].sum()) if "is_sample" in transactions_df.columns and not transactions_df.empty else 0
    user_count = int(len(transactions_df) - sample_count) if transactions_df is not None else 0
    story.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} &nbsp;|&nbsp; "
            f"Transactions Included: {kpis['transaction_count']} "
            f"(Synthetic Sample: {sample_count}, User-Entered/Imported: {user_count})",
            small_style,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.5, color=violet, spaceBefore=6, spaceAfter=10))

    # --- KPI Summary Table ---
    story.append(Paragraph("1. Executive Financial Summary", h2_style))
    kpi_data = [
        ["Metric", "Value", "Metric", "Value"],
        ["Total Income", _fmt_pdf_money(kpis["total_income"]), "Net Savings", _fmt_pdf_money(kpis["net_savings"])],
        ["Consumption Expenses", _fmt_pdf_money(kpis["total_expenses"]), "Savings Rate", f"{kpis['savings_rate']:.2f}%"],
        ["Allocated Savings (SIP/FD)", _fmt_pdf_money(kpis["allocated_savings"]), "Avg Transaction", _fmt_pdf_money(kpis["avg_transaction"])],
        ["Top Spending Category", kpis["top_category"], "Top Category Spend", _fmt_pdf_money(kpis["top_category_amount"])],
    ]
    kpi_tbl = Table(kpi_data, colWidths=[1.85 * inch, 1.7 * inch, 1.85 * inch, 1.7 * inch])
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("BACKGROUND", (0, 1), (-1, -1), light_bg),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 1), (-1, -1), navy),
        ("GRID", (0, 0), (-1, -1), 0.5, border_col),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 10))

    # --- Embedded Charts ---
    story.append(Paragraph("2. Visual Trend Overview", h2_style))
    ie_buf = visualizations.matplotlib_report_income_expense_png(m_sum)
    cat_buf = visualizations.matplotlib_report_category_png(cat_sum)
    story.append(Image(ie_buf, width=6.9 * inch, height=3.05 * inch))
    story.append(Spacer(1, 6))
    story.append(Image(cat_buf, width=6.9 * inch, height=2.85 * inch))
    story.append(Spacer(1, 8))

    # --- Major Spending Categories Table ---
    story.append(Paragraph("3. Major Spending Categories", h2_style))
    if not cat_sum.empty:
        cat_rows = [["Category", "Class", "Transactions", "Total Spent", "Avg Amount", "Share %"]]
        for _, r in cat_sum.head(10).iterrows():
            cat_rows.append([
                str(r["category"]),
                str(r["spending_class"]),
                str(int(r["transaction_count"])),
                _fmt_pdf_money(float(r["total_amount"])),
                _fmt_pdf_money(float(r["avg_amount"])),
                f"{float(r['share_pct']):.1f}%",
            ])
        cat_tbl = Table(cat_rows, colWidths=[1.6 * inch, 1.05 * inch, 0.85 * inch, 1.35 * inch, 1.25 * inch, 0.9 * inch])
        cat_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), violet),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.2),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
            ("GRID", (0, 0), (-1, -1), 0.4, border_col),
            ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(cat_tbl)
    else:
        story.append(Paragraph("No consumption expenses recorded in the selected period.", body_style))

    # --- Budget Performance Table ---
    b_title = f"4. Budget Performance ({budget_month})" if budget_month else "4. Budget Performance (Latest Records)"
    story.append(Paragraph(b_title, h2_style))
    if not perf_df.empty:
        b_rows = [["Month", "Category", "Planned", "Actual", "Remaining", "Util %", "Status"]]
        for _, r in perf_df.head(14).iterrows():
            b_rows.append([
                str(r["month"]),
                str(r["category"]),
                _fmt_pdf_money(float(r["planned_budget"])),
                _fmt_pdf_money(float(r["actual_spent"])),
                _fmt_pdf_money(float(r["remaining_budget"])),
                f"{float(r['utilization_pct']):.1f}%",
                str(r["status"]),
            ])
        b_tbl = Table(b_rows, colWidths=[0.75 * inch, 1.35 * inch, 1.08 * inch, 1.08 * inch, 1.08 * inch, 0.72 * inch, 0.94 * inch])
        b_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
            ("GRID", (0, 0), (-1, -1), 0.4, border_col),
            ("ALIGN", (2, 1), (5, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(b_tbl)
    else:
        story.append(Paragraph("No monthly budgets configured for this selection.", body_style))

    # --- Key Insights ---
    story.append(Paragraph("5. Rule-Based Financial Insights", h2_style))
    for item in ins_list[:8]:
        story.append(Paragraph(f"• <b>{item['title']}</b> [{item['category']}]: {item['message']}", body_style))
        story.append(Spacer(1, 3))

    # --- Methodology & Privacy Note ---
    story.append(HRFlowable(width="100%", thickness=0.8, color=border_col, spaceBefore=12, spaceAfter=6))
    story.append(Paragraph("Calculation Methodology &amp; Disclaimer", h2_style))
    story.append(
        Paragraph(
            "<b>Net Savings</b> = Total Income − Consumption Expenses (excluding dedicated 'Savings' transfer "
            "entries such as SIPs/FDs so they are not double-counted as spending). "
            "<b>Savings Rate (%)</b> = (Net Savings ÷ Total Income) × 100. "
            "<b>Budget Utilization (%)</b> = (Actual Spent ÷ Planned Budget) × 100; Warning ≥ 80%, Exceeded &gt; 100%. "
            "<b>High-Expense Outliers</b> are identified via Tukey's IQR Upper Fence (Q3 + 1.5 × IQR). "
            "Insights are generated strictly by deterministic Python rules—no AI/LLM fabrication is used.",
            small_style,
        )
    )
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "<b>Synthetic Data Notice:</b> Records tagged as synthetic sample data are artificially generated for "
            "portfolio demonstration and testing. Do not present them as real personal financial records.",
            small_style,
        )
    )

    doc.build(story)
    pdf_bytes = buf.getvalue()
    buf.close()

    if save_to_path is not None:
        save_to_path.parent.mkdir(parents=True, exist_ok=True)
        save_to_path.write_bytes(pdf_bytes)

    return pdf_bytes
