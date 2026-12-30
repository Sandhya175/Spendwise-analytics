"""
Visualization Module for SpendWise Analytics.

Demonstrates three complementary Python plotting libraries styled cohesively
in the SpendWise dark navy & violet visual theme:
  - Plotly     : Interactive dashboard charts with hover tooltips
  - Matplotlib : Clean static charts (used in Analysis & PDF report export)
  - Seaborn    : Statistical distributions, box plots, and category heatmaps
"""

from __future__ import annotations

from io import BytesIO

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

import config

# Apply global dark styling for Matplotlib / Seaborn
def _style_mpl_dark(ax: plt.Axes, fig: plt.Figure) -> None:
    fig.patch.set_facecolor(config.THEME["bg_secondary"])
    ax.set_facecolor(config.THEME["bg_primary"])
    ax.tick_params(colors=config.THEME["text_muted"], labelsize=9)
    ax.xaxis.label.set_color(config.THEME["text_primary"])
    ax.yaxis.label.set_color(config.THEME["text_primary"])
    ax.title.set_color(config.THEME["text_primary"])
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(config.THEME["border"])
    ax.grid(color=config.THEME["border"], alpha=0.35, linestyle="--", linewidth=0.6)


def _apply_plotly_theme(fig: go.Figure, title: str = "", height: int = 380) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=config.THEME["text_primary"]), x=0.01),
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(11,16,32,0.55)",
        font=dict(color=config.THEME["text_primary"], family="Inter, Segoe UI, sans-serif", size=12),
        margin=dict(l=16, r=16, t=48, b=24),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=config.THEME["text_muted"], size=11),
        ),
        xaxis=dict(gridcolor="rgba(38,50,84,0.45)", zerolinecolor="rgba(38,50,84,0.6)"),
        yaxis=dict(gridcolor="rgba(38,50,84,0.45)", zerolinecolor="rgba(38,50,84,0.6)"),
        hovermode="x unified",
    )
    return fig


# ===========================================================================
# PLOTLY INTERACTIVE CHARTS
# ===========================================================================
def plotly_income_vs_expense_trend(monthly_df: pd.DataFrame) -> go.Figure:
    """Grouped bar + savings line showing monthly income, expenses, and net savings."""
    fig = go.Figure()
    if monthly_df.empty:
        return _apply_plotly_theme(fig, "Income vs. Expenses Trend (No Data)")

    fig.add_trace(
        go.Bar(
            x=monthly_df["month_name"],
            y=monthly_df["total_income"],
            name="Income",
            marker_color=config.THEME["income"],
            hovertemplate=f"Income: {config.CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=monthly_df["month_name"],
            y=monthly_df["total_expenses"],
            name="Expenses",
            marker_color=config.THEME["expense"],
            hovertemplate=f"Expenses: {config.CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["month_name"],
            y=monthly_df["net_savings"],
            name="Net Savings",
            mode="lines+markers",
            line=dict(color=config.THEME["accent_secondary"], width=3),
            marker=dict(size=7, color=config.THEME["accent_primary"]),
            hovertemplate=f"Net Savings: {config.CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
        )
    )
    fig.update_layout(barmode="group")
    return _apply_plotly_theme(fig, "Monthly Income vs. Expenses & Net Savings")


def plotly_monthly_expense_bar(monthly_df: pd.DataFrame) -> go.Figure:
    """Bar chart comparing monthly consumption expenses."""
    if monthly_df.empty:
        return _apply_plotly_theme(go.Figure(), "Monthly Expense Comparison (No Data)")

    fig = px.bar(
        monthly_df,
        x="month_name",
        y="total_expenses",
        text_auto=".2s",
        color="total_expenses",
        color_continuous_scale=["#38BDF8", "#7C3AED", "#F43F5E"],
    )
    fig.update_traces(
        textposition="outside",
        hovertemplate=f"%{{x}}<br>Expenses: {config.CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
    )
    fig.update_coloraxes(showscale=False)
    fig.update_yaxes(title=f"Amount ({config.CURRENCY_SYMBOL})")
    fig.update_xaxes(title="")
    return _apply_plotly_theme(fig, "Monthly Expense Comparison")


def plotly_category_donut(cat_df: pd.DataFrame, title: str = "Expense Distribution by Category") -> go.Figure:
    """Interactive donut chart for category-wise spending shares."""
    if cat_df.empty:
        return _apply_plotly_theme(go.Figure(), f"{title} (No Data)")

    fig = px.pie(
        cat_df,
        names="category",
        values="total_amount",
        hole=0.52,
        color_discrete_sequence=config.CHART_COLOR_SEQUENCE,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate=f"<b>%{{label}}</b><br>{config.CURRENCY_SYMBOL}%{{value:,.2f}} (%{{percent}})<extra></extra>",
    )
    fig = _apply_plotly_theme(fig, title, height=380)
    fig.update_layout(hovermode="closest", showlegend=False)
    return fig


def plotly_budget_vs_actual(perf_df: pd.DataFrame, title: str = "Budget vs. Actual Spending") -> go.Figure:
    """Horizontal/grouped bar comparing planned budget vs actual spend by category."""
    fig = go.Figure()
    if perf_df.empty:
        return _apply_plotly_theme(fig, f"{title} (No Data)")

    bar_colors = perf_df["status"].map({
        "Healthy": config.THEME["income"],
        "Warning": config.THEME["warning"],
        "Exceeded": config.THEME["expense"],
    }).fillna(config.THEME["accent_primary"])

    fig.add_trace(
        go.Bar(
            y=perf_df["category"],
            x=perf_df["planned_budget"],
            name="Planned Budget",
            orientation="h",
            marker_color="rgba(148,163,184,0.35)",
            marker_line=dict(color=config.THEME["text_muted"], width=1),
            hovertemplate=f"Planned: {config.CURRENCY_SYMBOL}%{{x:,.2f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=perf_df["category"],
            x=perf_df["actual_spent"],
            name="Actual Spent",
            orientation="h",
            marker_color=bar_colors,
            hovertemplate=f"Actual: {config.CURRENCY_SYMBOL}%{{x:,.2f}}<extra></extra>",
        )
    )
    fig.update_layout(barmode="overlay", yaxis=dict(autorange="reversed"))
    return _apply_plotly_theme(fig, title, height=max(360, len(perf_df) * 38))


def plotly_savings_trend(savings_df: pd.DataFrame) -> go.Figure:
    """Dual-axis chart displaying monthly savings rate and cumulative net savings."""
    fig = go.Figure()
    if savings_df.empty:
        return _apply_plotly_theme(fig, "Savings Trend (No Data)")

    fig.add_trace(
        go.Bar(
            x=savings_df["month_name"],
            y=savings_df["savings_rate"],
            name="Monthly Savings Rate (%)",
            marker_color=config.THEME["accent_primary"],
            opacity=0.85,
            hovertemplate="Savings Rate: %{y:.1f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=savings_df["month_name"],
            y=savings_df["rolling_3m_savings_rate"],
            name="3-Mo Rolling Avg (%)",
            mode="lines+markers",
            line=dict(color=config.THEME["income"], width=3),
            hovertemplate="3-Mo Avg: %{y:.1f}%<extra></extra>",
        )
    )
    fig.update_yaxes(title="Savings Rate (%)")
    return _apply_plotly_theme(fig, "Savings Rate Trend & 3-Month Moving Average")


def plotly_mom_growth(monthly_df: pd.DataFrame) -> go.Figure:
    """Color-coded Month-over-Month expense growth bar chart."""
    data = monthly_df.dropna(subset=["mom_expense_growth_pct"]).copy()
    if data.empty:
        return _apply_plotly_theme(go.Figure(), "Month-over-Month Expense Growth (Need 2+ Months)")

    colors = [
        config.THEME["expense"] if val > 0 else config.THEME["income"]
        for val in data["mom_expense_growth_pct"]
    ]
    fig = go.Figure(
        go.Bar(
            x=data["month_name"],
            y=data["mom_expense_growth_pct"],
            marker_color=colors,
            text=[f"{v:+.1f}%" for v in data["mom_expense_growth_pct"]],
            textposition="outside",
            hovertemplate="MoM Growth: %{y:+.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(title="Growth (%)")
    return _apply_plotly_theme(fig, "Month-over-Month (MoM) Expense Growth %")


def plotly_payment_methods(pay_df: pd.DataFrame) -> go.Figure:
    """Bar chart showing spending distribution by payment method."""
    if pay_df.empty:
        return _apply_plotly_theme(go.Figure(), "Payment Method Distribution (No Data)")

    fig = px.bar(
        pay_df,
        x="payment_method",
        y="total_amount",
        color="payment_method",
        color_discrete_sequence=config.CHART_COLOR_SEQUENCE,
        text_auto=".2s",
    )
    fig.update_traces(
        textposition="outside",
        hovertemplate=f"%{{x}}<br>Total: {config.CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
    )
    fig.update_layout(showlegend=False)
    fig.update_yaxes(title=f"Total Spent ({config.CURRENCY_SYMBOL})")
    fig.update_xaxes(title="")
    return _apply_plotly_theme(fig, "Payment Method Distribution")


def plotly_essential_vs_discretionary(ed_df: pd.DataFrame) -> go.Figure:
    """Donut chart comparing Essential vs Discretionary spending."""
    if ed_df.empty:
        return _apply_plotly_theme(go.Figure(), "Essential vs. Discretionary (No Data)")

    color_map = {
        "Essential": config.THEME["accent_cyan"],
        "Discretionary": config.THEME["expense"],
        "Savings": config.THEME["income"],
    }
    fig = px.pie(
        ed_df,
        names="spending_class",
        values="total_amount",
        hole=0.55,
        color="spending_class",
        color_discrete_map=color_map,
    )
    fig.update_traces(
        textinfo="percent+label",
        hovertemplate=f"<b>%{{label}}</b><br>{config.CURRENCY_SYMBOL}%{{value:,.2f}} (%{{percent}})<extra></extra>",
    )
    fig = _apply_plotly_theme(fig, "Essential vs. Discretionary Spending", height=340)
    fig.update_layout(hovermode="closest")
    return fig


def plotly_weekday_weekend(day_df: pd.DataFrame) -> go.Figure:
    """Bar chart comparing average and total spend by day of the week."""
    if day_df.empty:
        return _apply_plotly_theme(go.Figure(), "Day-of-Week Spending Pattern (No Data)")

    fig = px.bar(
        day_df,
        x="day_name",
        y="total_amount",
        color="day_type",
        color_discrete_map={"Weekday": config.THEME["accent_primary"], "Weekend": config.THEME["warning"]},
        hover_data=["transaction_count", "avg_amount"],
    )
    fig.update_yaxes(title=f"Total Spent ({config.CURRENCY_SYMBOL})")
    fig.update_xaxes(title="")
    return _apply_plotly_theme(fig, "Day-of-Week Spending Pattern (Weekday vs. Weekend)")


# ===========================================================================
# SEABORN & MATPLOTLIB STATIC CHARTS (For Analysis Page & PDF Reports)
# ===========================================================================
def seaborn_category_month_heatmap(pivot_df: pd.DataFrame) -> plt.Figure:
    """Seaborn heatmap of monthly expenditure intensity by category."""
    fig, ax = plt.subplots(figsize=(10, max(4.2, len(pivot_df) * 0.45)))
    fig.patch.set_facecolor(config.THEME["bg_secondary"])
    ax.set_facecolor(config.THEME["bg_primary"])

    if pivot_df.empty:
        ax.text(0.5, 0.5, "No expense data available", ha="center", va="center", color=config.THEME["text_muted"])
        ax.set_axis_off()
        return fig

    sns.heatmap(
        pivot_df,
        cmap="magma",
        annot=len(pivot_df.columns) <= 12,
        fmt=".0f",
        linewidths=0.4,
        linecolor=config.THEME["bg_secondary"],
        cbar_kws={"label": f"Amount ({config.CURRENCY_SYMBOL})"},
        annot_kws={"size": 7.5},
        ax=ax,
    )
    ax.set_title("Category × Month Expense Intensity Heatmap", color=config.THEME["text_primary"], fontsize=12, pad=12)
    ax.set_xlabel("Month", color=config.THEME["text_primary"])
    ax.set_ylabel("Category", color=config.THEME["text_primary"])
    ax.tick_params(colors=config.THEME["text_muted"], labelsize=8.5)
    cbar = ax.collections[0].colorbar
    cbar.ax.yaxis.set_tick_params(color=config.THEME["text_muted"], labelsize=8)
    plt.setp(cbar.ax.get_yticklabels(), color=config.THEME["text_muted"])
    cbar.set_label(f"Amount ({config.CURRENCY_SYMBOL})", color=config.THEME["text_primary"])
    plt.tight_layout()
    return fig


def seaborn_expense_distribution(expense_df: pd.DataFrame) -> plt.Figure:
    """Two-panel Matplotlib + Seaborn distribution plot (Histogram+KDE and Category Boxplot)."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    fig.patch.set_facecolor(config.THEME["bg_secondary"])

    if expense_df.empty:
        for ax in axes:
            ax.text(0.5, 0.5, "No data", ha="center", va="center", color=config.THEME["text_muted"])
            ax.set_axis_off()
        return fig

    # Left: Histogram + KDE
    _style_mpl_dark(axes[0], fig)
    sns.histplot(
        expense_df["amount"],
        kde=True,
        bins=25,
        color=config.THEME["accent_primary"],
        edgecolor=config.THEME["border"],
        ax=axes[0],
    )
    mean_val = expense_df["amount"].mean()
    med_val = expense_df["amount"].median()
    axes[0].axvline(mean_val, color=config.THEME["warning"], linestyle="--", linewidth=1.6, label=f"Mean: {config.CURRENCY_SYMBOL}{mean_val:,.0f}")
    axes[0].axvline(med_val, color=config.THEME["income"], linestyle="-", linewidth=1.6, label=f"Median: {config.CURRENCY_SYMBOL}{med_val:,.0f}")
    axes[0].set_title("Transaction Amount Distribution (Seaborn)", fontsize=11)
    axes[0].set_xlabel(f"Expense Amount ({config.CURRENCY_SYMBOL})")
    axes[0].set_ylabel("Frequency")
    axes[0].legend(facecolor=config.THEME["bg_card"], edgecolor=config.THEME["border"], labelcolor=config.THEME["text_primary"], fontsize=8)

    # Right: Top 6 categories boxplot showing spread & outliers
    _style_mpl_dark(axes[1], fig)
    top_cats = expense_df.groupby("category")["amount"].sum().nlargest(6).index.tolist()
    subset = expense_df[expense_df["category"].isin(top_cats)]
    sns.boxplot(
        data=subset,
        y="category",
        x="amount",
        hue="category",
        palette=config.CHART_COLOR_SEQUENCE[: len(top_cats)],
        legend=False,
        ax=axes[1],
        flierprops=dict(marker="o", markerfacecolor=config.THEME["expense"], markersize=4, alpha=0.8),
    )
    axes[1].set_title("Top 6 Categories Spread & Outliers (IQR)", fontsize=11)
    axes[1].set_xlabel(f"Expense Amount ({config.CURRENCY_SYMBOL})")
    axes[1].set_ylabel("")

    plt.tight_layout()
    return fig


def matplotlib_report_income_expense_png(monthly_df: pd.DataFrame) -> BytesIO:
    """Render a crisp light-background Matplotlib chart for PDF report embedding."""
    buf = BytesIO()
    fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=160)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F8FAFC")

    if not monthly_df.empty:
        x = np.arange(len(monthly_df))
        width = 0.36
        ax.bar(x - width / 2, monthly_df["total_income"], width, label="Income", color="#10B981")
        ax.bar(x + width / 2, monthly_df["total_expenses"], width, label="Expenses", color="#F43F5E")
        ax.plot(x, monthly_df["net_savings"], color="#7C3AED", marker="o", linewidth=2, markersize=4.5, label="Net Savings")
        ax.set_xticks(x)
        ax.set_xticklabels(monthly_df["month_name"], rotation=30, ha="right", fontsize=7.5)
        ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
    else:
        ax.text(0.5, 0.5, "No transactions in selected period", ha="center", va="center", color="#64748B")

    ax.set_title("Monthly Income vs. Expenses & Net Savings", fontsize=10.5, fontweight="bold", color="#0F172A", pad=10)
    ax.set_ylabel(f"Amount ({config.CURRENCY_CODE})", fontsize=8.5, color="#334155")
    ax.grid(axis="y", color="#CBD5E1", linestyle="--", linewidth=0.5, alpha=0.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    plt.tight_layout()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def matplotlib_report_category_png(cat_df: pd.DataFrame) -> BytesIO:
    """Render a crisp horizontal bar chart of top categories for PDF report embedding."""
    buf = BytesIO()
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=160)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F8FAFC")

    if not cat_df.empty:
        top = cat_df.head(8).iloc[::-1]
        bars = ax.barh(top["category"], top["total_amount"], color="#7C3AED", height=0.62)
        for bar, share in zip(bars, top["share_pct"]):
            ax.text(
                bar.get_width() + max(top["total_amount"].max() * 0.015, 10),
                bar.get_y() + bar.get_height() / 2,
                f"{config.CURRENCY_CODE} {bar.get_width():,.0f} ({share:.1f}%)",
                va="center",
                fontsize=7.2,
                color="#1E293B",
            )
        ax.set_xlim(0, top["total_amount"].max() * 1.28)
    else:
        ax.text(0.5, 0.5, "No expenses in selected period", ha="center", va="center", color="#64748B")

    ax.set_title("Top Spending Categories", fontsize=10.5, fontweight="bold", color="#0F172A", pad=10)
    ax.set_xlabel(f"Total Spent ({config.CURRENCY_CODE})", fontsize=8.5, color="#334155")
    ax.grid(axis="x", color="#CBD5E1", linestyle="--", linewidth=0.5, alpha=0.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    plt.tight_layout()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf
