"""
build_dashboard.py - Round 1 dashboard for Chleo (CEO).

Reads the CSVs in data/, calculates the metrics, backtests the early-warning
rules, draws the charts and writes one self-contained HTML file.

Run from the repo root:
    python dashboard/build_dashboard.py

Outputs (inside dashboard/):
    dashboard.html   the dashboard (open in any browser; charts are embedded)
    charts/*.png     each chart as an image (reuse in slides)
    metrics/*.csv    every number on the dashboard (reuse in Power BI / Tableau)

The script is split into numbered STEPS. Each step only uses what the earlier
steps produced, so you can run it top to bottom and read it the same way.
"""
import base64
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw to files, no window
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
from jinja2 import Template

# =============================================================================
# STEP 0 - Settings. Every assumption lives here, so it is easy to change.
# =============================================================================
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = Path(__file__).resolve().parent
(OUT / "charts").mkdir(exist_ok=True)
(OUT / "metrics").mkdir(exist_ok=True)

LOSS_APPETITE_EUR = 1_000_000   # assumption: yearly net-loss appetite (like a counterparty limit)
CONCENTRATION_LIMIT = 0.20      # assumption: no single risk type above 20% of total losses
WINDOW_DAYS = 90                # backtest looks at the last 90 days at each month end
BLIND_SPOT_LOSS_EUR = 25_000    # rule 1: Green-rated risk with this much loss in the window
CLUSTER_MIN_EVENTS = 5          # rule 2: at least this many small events ...
CLUSTER_MAX_LOSS_EUR = 1_000    # ... each below this amount ...
CLUSTER_MIN_DEPTS = 2           # ... coming from at least this many departments
KRI_RED_MONTHS = 2              # rule 3: KRI red this many months in a row ...
SIGNAL_LOOKBACK_DAYS = 31       # ... plus a forward signal for the same process in the last month
CHANGE_SIGNAL_TYPES = ["IT_Change_Ticket", "Vendor_Audit"]  # upcoming changes, not symptoms like complaints

# Colours used everywhere, so the charts look like one family
GREY, ACCENT, RED, AMBER, INK = "#B8B8B8", "#2F5D8A", "#C0392B", "#E0A526", "#222222"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#999999", "axes.titleweight": "bold", "axes.titlesize": 12})


def eur(v):
    """Short euro format for cards and labels: 729405 -> '€729K'."""
    if abs(v) >= 1e6:
        return "€" + f"{v / 1e6:.2f}".rstrip("0").rstrip(".") + "M"   # 1.00 -> 1, 1.20 -> 1.2
    return f"€{v / 1e3:.0f}K" if abs(v) >= 1e3 else f"€{v:.0f}"


# =============================================================================
# STEP 1 - Load the data.
# =============================================================================
tax = pd.read_csv(DATA / "risk_taxonomy.csv")
rcsa = pd.read_csv(DATA / "rcsa_register.csv")
losses = pd.read_csv(DATA / "loss_events.csv", parse_dates=["Date"])
kri = pd.read_csv(DATA / "kri_metrics.csv")
signals = pd.read_csv(DATA / "forward_signals.csv", parse_dates=["Date"])
benchmarks = pd.read_csv(OUT / "benchmarks.csv")
risk_name = dict(zip(tax.Risk_ID, tax.Risk_Name))
risk_name["Unclassified"] = "Unclassified"

# =============================================================================
# STEP 2 - Get the AI tags for every loss event.
# Once your n8n tagger has run, save its output as data/ai_tagged_events.csv
# (columns: Event_ID, AI_Risk_ID, AI_Process_ID) and the dashboard uses it.
# Until then the answer key stands in as a "perfect tagger" (best case).
# =============================================================================
ai_file = DATA / "ai_tagged_events.csv"
if ai_file.exists():
    ai = pd.read_csv(ai_file)[["Event_ID", "AI_Risk_ID", "AI_Process_ID"]]
    TAG_SOURCE = "AI tagger output (data/ai_tagged_events.csv)"
else:
    ai = (pd.read_csv(DATA / "loss_events_labels.csv")
          .rename(columns={"True_Risk_ID": "AI_Risk_ID", "True_Process_ID": "AI_Process_ID"})
          [["Event_ID", "AI_Risk_ID", "AI_Process_ID"]])
    TAG_SOURCE = "answer key as a perfect tagger (best case until the n8n output is added)"
ev = losses.merge(ai, on="Event_ID", how="left")

# =============================================================================
# STEP 3 - Headline metrics.
# =============================================================================
total_loss = ev.Financial_Loss_EUR.sum()
appetite_used = total_loss / LOSS_APPETITE_EUR

uncl = ev[ev.Mapped_Risk_ID == "Unclassified"]
uncl_events, uncl_loss = len(uncl), uncl.Financial_Loss_EUR.sum()

# Concentration: share of total loss per risk type, before (today's tags) and after (AI tags)
conc = pd.DataFrame({
    "share_before": ev.groupby("Mapped_Risk_ID").Financial_Loss_EUR.sum() / total_loss,
    "share_after": ev.groupby("AI_Risk_ID").Financial_Loss_EUR.sum() / total_loss,
}).fillna(0.0)
conc["risk_name"] = [risk_name.get(i, i) for i in conc.index]
conc["over_limit_after"] = conc.share_after > CONCENTRATION_LIMIT
conc = conc.sort_values("share_after", ascending=False)
top_risk = conc.index[0]
top_before, top_after = conc.loc[top_risk, "share_before"], conc.loc[top_risk, "share_after"]

# =============================================================================
# STEP 4 - RCSA vs evidence: which Green ratings does the evidence contradict?
# =============================================================================
evidence = (ev.groupby(["AI_Process_ID", "AI_Risk_ID"])
            .agg(events=("Event_ID", "count"), net_loss=("Financial_Loss_EUR", "sum"))
            .reset_index().rename(columns={"AI_Process_ID": "Process_ID", "AI_Risk_ID": "Risk_ID"}))
red_months = (kri[kri.Status == "Red"].groupby(["Process_ID", "Risk_ID"]).size()
              .rename("red_kri_months").reset_index())
rc = (rcsa.merge(evidence, on=["Process_ID", "Risk_ID"], how="left")
          .merge(red_months, on=["Process_ID", "Risk_ID"], how="left")
          .fillna({"events": 0, "net_loss": 0.0, "red_kri_months": 0}))
rc["contradicted"] = (rc.Residual_Risk == "Green") & (
    (rc.net_loss >= BLIND_SPOT_LOSS_EUR) | (rc.events >= CLUSTER_MIN_EVENTS) | (rc.red_kri_months >= KRI_RED_MONTHS))
green_total = int((rc.Residual_Risk == "Green").sum())
contradicted = rc[rc.contradicted].sort_values("net_loss", ascending=False)

# =============================================================================
# STEP 5 - Backtest: replay the year month by month.
# At each month end the rules only see data up to that day. We run it twice:
#   "today"  = current manual tags, no join between KRIs and forward signals
#   "with AI" = AI tags, plus the KRI + forward-signal check
# =============================================================================
month_ends = pd.date_range("2025-12-31", "2026-11-30", freq="ME")
green = rcsa[rcsa.Residual_Risk == "Green"]
kri["Month_End"] = pd.to_datetime(kri.Month) + pd.offsets.MonthEnd(0)


def recent_change_signals(process_id, month_end):
    """Change tickets and vendor audits for one process, dated in the month before month_end."""
    return signals[(signals.Process_ID == process_id) & (signals.Source_Type.isin(CHANGE_SIGNAL_TYPES))
                   & (signals.Date <= month_end) & (signals.Date > month_end - pd.Timedelta(days=SIGNAL_LOOKBACK_DAYS))]


def run_backtest(risk_col, process_col, with_convergence):
    alerts = []
    for m in month_ends:
        win = ev[(ev.Date > m - pd.Timedelta(days=WINDOW_DAYS)) & (ev.Date <= m)]

        # Rule 1 - blind spot: Green-rated risk losing real money.
        # With AI tags we know the process. Today's manual tags have none, so a loss counts
        # towards the RCSA rows of the department that logged it - that is how it works today.
        for _, g in green.iterrows():
            hit = win[win[risk_col] == g.Risk_ID]
            hit = hit[hit[process_col] == g.Process_ID] if process_col else hit[hit.Department == g.Department]
            if hit.Financial_Loss_EUR.sum() >= BLIND_SPOT_LOSS_EUR:
                alerts.append({"month_end": m, "rule": "Blind spot", "key": f"{g.Process_ID} / {g.Risk_ID}",
                               "risk": g.Risk_ID, "process": g.Process_ID,
                               "evidence": f"{len(hit)} events, {eur(hit.Financial_Loss_EUR.sum())} in 90 days, RCSA Green"})

        # Rule 2 - cluster: many small events for one risk, across departments
        small = win[(win.Financial_Loss_EUR < CLUSTER_MAX_LOSS_EUR) & (win[risk_col] != "Unclassified")]
        for risk, g in small.groupby(risk_col):
            if len(g) >= CLUSTER_MIN_EVENTS and g.Department.nunique() >= CLUSTER_MIN_DEPTS:
                alerts.append({"month_end": m, "rule": "Recurring cluster", "key": risk, "risk": risk, "process": "",
                               "evidence": f"{len(g)} small events across {g.Department.nunique()} departments in 90 days"})

        # Rule 3 - convergence: KRI red for months in a row + an upcoming change for the same process
        if with_convergence:
            for (kri_id, proc, risk), g in kri[kri.Month_End <= m].groupby(["KRI_ID", "Process_ID", "Risk_ID"]):
                last = g.sort_values("Month_End").Status.tail(KRI_RED_MONTHS)
                if len(last) == KRI_RED_MONTHS and (last == "Red").all():
                    sig = recent_change_signals(proc, m)
                    if len(sig):
                        alerts.append({"month_end": m, "rule": "Systemic early warning", "key": f"{proc} / {risk}",
                                       "risk": risk, "process": proc,
                                       "evidence": f"KRI red {KRI_RED_MONTHS}+ months; signals: {', '.join(sig.Signal_ID)}"})

    all_alerts = pd.DataFrame(alerts, columns=["month_end", "rule", "key", "risk", "process", "evidence"])
    first = all_alerts.sort_values("month_end").groupby(["rule", "key"], as_index=False).first()
    return first


first_ai = run_backtest("AI_Risk_ID", "AI_Process_ID", with_convergence=True)
first_today = run_backtest("Mapped_Risk_ID", None, with_convergence=False)


def after_alert(row):
    """What happened after the first alert: losses still to come, or days until the predicted impact."""
    if row.rule == "Systemic early warning":
        sig = recent_change_signals(row.process, row.month_end)  # the signals that triggered the alert
        impact =(sig.Date + pd.to_timedelta(sig.Predicted_Impact_Horizon.str.slice(0, 2).astype(int), unit="D")).max()
        return pd.Series({"events_after": 0, "loss_after": 0.0, "lead_time_days": (impact - row.month_end).days,
                          "impact_date": impact.date()})
    hit = ev[(ev.AI_Risk_ID == row.risk) & (ev.Date > row.month_end)]
    if row.process:
        hit = hit[hit.AI_Process_ID == row.process]
    return pd.Series({"events_after": len(hit), "loss_after": hit.Financial_Loss_EUR.sum(),
                      "lead_time_days": None, "impact_date": None})


first_ai = pd.concat([first_ai, first_ai.apply(after_alert, axis=1)], axis=1)
first_ai["risk_name"] = first_ai.risk.map(risk_name)
today_date = dict(zip(zip(first_today.rule, first_today.key), first_today.month_end))
first_ai["today_date"] = [today_date.get((r, k)) for r, k in zip(first_ai.rule, first_ai.key)]
first_ai["caught_today"] = first_ai.today_date.notna()
first_ai = first_ai.sort_values("month_end")
loss_after_alerts = first_ai.loss_after.sum()

# =============================================================================
# STEP 6 - Charts. One function per chart; each saves a PNG and returns its path.
# =============================================================================
def chart_concentration():
    top = conc.head(7)
    if "Unclassified" not in top.index:
        top = pd.concat([top, conc.loc[["Unclassified"]]])
    top = top.iloc[::-1]  # biggest at the top of a horizontal chart
    fig, ax = plt.subplots(figsize=(9, 4.6))
    y = range(len(top))
    ax.barh([i + 0.2 for i in y], top.share_before * 100, height=0.38, color=GREY, label="Today's tags")
    ax.barh([i - 0.2 for i in y], top.share_after * 100, height=0.38,
            color=[RED if o else ACCENT for o in top.over_limit_after], label="After AI tagging")
    for i, (b, a) in enumerate(zip(top.share_before, top.share_after)):
        ax.text(a * 100 + 0.4, i - 0.2, f"{a:.1%}", va="center", fontsize=9, color=INK)
        ax.text(b * 100 + 0.4, i + 0.2, f"{b:.0%}", va="center", fontsize=8, color="#777777")
    ax.axvline(CONCENTRATION_LIMIT * 100, color=RED, ls="--", lw=1.2)
    ax.text(CONCENTRATION_LIMIT * 100 + 0.4, len(top) - 0.45, f"{CONCENTRATION_LIMIT:.0%} limit",
            color=RED, fontsize=9)
    ax.set_yticks(list(y), top.risk_name)
    ax.set_xlabel("Share of total net loss (%)")
    ax.set_title("What tagging reveals: share of losses by risk type")
    ax.legend(loc="center right", frameon=False)
    path = OUT / "charts" / "1_concentration.png"
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)
    return path


def chart_backtest():
    rows = first_ai[first_ai.rule != "Systemic early warning"].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 1.1 + 1.0 * len(rows)))
    for i, r in rows.iterrows():
        hit = ev[ev.AI_Risk_ID == r.risk]
        if r.process:
            hit = hit[hit.AI_Process_ID == r.process]
        size = 20 + hit.Financial_Loss_EUR / 120
        before = hit.Date <= r.month_end
        ax.scatter(hit.Date[before], [i] * before.sum(), s=size[before], color=GREY, alpha=0.8, zorder=2)
        ax.scatter(hit.Date[~before], [i] * (~before).sum(), s=size[~before], color=ACCENT, alpha=0.85, zorder=2)
        ax.scatter([r.month_end], [i], marker="v", s=140, color=RED, zorder=3)
        ax.annotate(f"AI alert {r.month_end:%d %b}", (r.month_end, i), xytext=(0, 13), textcoords="offset points",
                    ha="center", fontsize=8.5, color=RED)
        today = f"today: flagged {pd.Timestamp(r.today_date):%d %b}" if r.caught_today else "today: never flagged"
        ax.text(month_ends[-1] + pd.Timedelta(days=8), i, today, va="center", fontsize=8.5, color="#555555")
    ax.set_yticks(range(len(rows)), [f"{r.rule}\n{r.risk} {r.risk_name}" for _, r in rows.iterrows()], fontsize=9)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_xlim(pd.Timestamp("2025-12-01"), month_ends[-1] + pd.Timedelta(days=105))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_title("Backtest: when the AI would have raised the alarm")
    ax.text(0.0, -0.22 if len(rows) > 1 else -0.35, "Dots = loss events (size = amount).   Grey: before the alert   Blue: after the alert",
            transform=ax.transAxes, fontsize=8.5, color="#555555")
    path = OUT / "charts" / "2_backtest.png"
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)
    return path


def chart_convergence():
    k = kri[kri.KRI_ID == "KRI-02"].sort_values("Month_End")
    green_t, red_t = k.Threshold_Green.iloc[0], k.Threshold_Red.iloc[0]
    proc = k.Process_ID.iloc[0]
    sig = signals[(signals.Process_ID == proc) & (signals.Source_Type.isin(["Vendor_Audit", "IT_Change_Ticket"]))
                  & (signals.Date >= "2026-11-01")]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.axhspan(red_t, max(k.Current_Value.max() * 1.15, red_t * 1.5), color=RED, alpha=0.08)
    ax.axhline(red_t, color=RED, ls="--", lw=1); ax.axhline(green_t, color="#3A8F5C", ls="--", lw=1)
    ax.text(k.Month_End.iloc[0], red_t + 1, f"Red threshold ({red_t:.0f} days)", color=RED, fontsize=8.5)
    ax.text(k.Month_End.iloc[0], green_t + 1, f"Green threshold ({green_t:.0f} days)", color="#3A8F5C", fontsize=8.5)
    colors = [RED if s == "Red" else AMBER if s == "Amber" else "#3A8F5C" for s in k.Status]
    ax.plot(k.Month_End, k.Current_Value, color=INK, lw=1.5, zorder=2)
    ax.scatter(k.Month_End, k.Current_Value, color=colors, s=40, zorder=3)
    # Signal labels sit in the empty lower-right area, one left and one right of their line, so they never overlap
    for n, (_, s) in enumerate(sig.iterrows()):
        ax.axvline(s.Date, color=ACCENT, lw=1, ls=":")
        label = "vendor audit:\npatching overdue" if s.Source_Type == "Vendor_Audit" else "\nAPI migration"
        left = n % 2 == 0                       # 1st label left of its line, 2nd label right of its line
        x = s.Date + pd.Timedelta(days=-2 if left else 2)
        y = 24 if left else 20
        ax.text(x, y, f"{s.Signal_ID} {label}", fontsize=8, color=ACCENT,
                ha="right" if left else "left", va="center")
    ew = first_ai[first_ai.rule == "Systemic early warning"]
    if len(ew):
        r = ew.iloc[0]
        impact = pd.Timestamp(r.impact_date)
        ax.axvline(impact, color=RED, lw=1, ls="--")
        ax.text(impact + pd.Timedelta(days=3), 57, f"predicted\nimpact\n{impact:%d %b}", fontsize=8, color=RED, va="top")
        ax.scatter([r.month_end], [k.Current_Value.max()], marker="v", s=150, color=RED, zorder=4)
        ax.annotate(f"AI alert {r.month_end:%d %b}: {int(r.lead_time_days)} days before impact",
                    (r.month_end, k.Current_Value.max()), xytext=(-215, 4), textcoords="offset points",
                    fontsize=8.5, color=RED)
    ax.set_xlim(pd.Timestamp("2025-12-15"), pd.Timestamp("2027-01-25"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylabel("Days")
    ax.set_title("Core cloud infrastructure: critical patch backlog vs upcoming change")
    path = OUT / "charts" / "3_convergence.png"
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)
    return path


charts = {"concentration": chart_concentration(), "backtest": chart_backtest(), "convergence": chart_convergence()}

# =============================================================================
# STEP 7 - Save the metrics and write the HTML page.
# =============================================================================
kpis = pd.DataFrame([
    {"metric": "Net operational loss (12 months)", "value": round(total_loss, 2)},
    {"metric": "Loss appetite (assumption)", "value": LOSS_APPETITE_EUR},
    {"metric": "Appetite used", "value": round(appetite_used, 4)},
    {"metric": "Unclassified events", "value": uncl_events},
    {"metric": "Unclassified events share", "value": round(uncl_events / len(ev), 4)},
    {"metric": "Unclassified loss", "value": round(uncl_loss, 2)},
    {"metric": f"Top risk share after AI tagging ({top_risk})", "value": round(top_after, 4)},
    {"metric": f"Top risk share with today's tags ({top_risk})", "value": round(top_before, 4)},
    {"metric": "Green RCSA ratings", "value": green_total},
    {"metric": "Green RCSA ratings contradicted by evidence", "value": len(contradicted)},
    {"metric": "AI early warnings (first alerts)", "value": len(first_ai)},
    {"metric": "Of those, also raised by today's process", "value": int(first_ai.caught_today.sum())},
    {"metric": "Net loss after the first AI alerts", "value": round(loss_after_alerts, 2)},
])
kpis.to_csv(OUT / "metrics" / "kpis.csv", index=False)
conc.to_csv(OUT / "metrics" / "concentration_by_risk.csv", index_label="Risk_ID")
rc.to_csv(OUT / "metrics" / "rcsa_vs_evidence.csv", index=False)
first_ai.to_csv(OUT / "metrics" / "backtest_alerts.csv", index=False)


def img(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


html = Template((OUT / "template.html").read_text(encoding="utf-8")).render(
    total=eur(total_loss), appetite=eur(LOSS_APPETITE_EUR), appetite_pct=f"{appetite_used:.0%}",
    appetite_bar=min(appetite_used, 1) * 100,
    uncl_events=uncl_events, n_events=len(ev), uncl_pct=f"{uncl_events / len(ev):.0%}", uncl_loss=eur(uncl_loss),
    top_name=risk_name[top_risk], top_after=f"{top_after:.0%}", top_before=f"{top_before:.0%}",
    limit=f"{CONCENTRATION_LIMIT:.0%}", breach=top_after > CONCENTRATION_LIMIT,
    contradicted=len(contradicted), green_total=green_total,
    n_alerts=len(first_ai), n_today=int(first_ai.caught_today.sum()), loss_after=eur(loss_after_alerts),
    alerts=[{"rule": r.rule, "risk": r.risk_name, "key": r.key, "date": f"{r.month_end:%d %b %Y}",
             "evidence": r.evidence,
             "after": (f"{int(r.lead_time_days)} days before predicted impact ({r.impact_date:%d %b})"
                       if r.rule == "Systemic early warning"
                       else f"{int(r.events_after)} more events, {eur(r.loss_after)}"),
             "today": f"Yes, {pd.Timestamp(r.today_date):%d %b}" if r.caught_today else "No"}
            for _, r in first_ai.iterrows()],
    contra=[{"rcsa": r.RCSA_ID, "process": r.Process_Name, "risk": risk_name[r.Risk_ID], "events": int(r.events),
             "loss": eur(r.net_loss), "red": int(r.red_kri_months)} for _, r in contradicted.iterrows()],
    benchmarks=benchmarks.to_dict("records"),
    img_conc=img(charts["concentration"]), img_back=img(charts["backtest"]), img_conv=img(charts["convergence"]),
    tag_source=TAG_SOURCE, appetite_raw=f"{LOSS_APPETITE_EUR:,}", window=WINDOW_DAYS,
    blind=eur(BLIND_SPOT_LOSS_EUR), cl_n=CLUSTER_MIN_EVENTS, cl_max=eur(CLUSTER_MAX_LOSS_EUR), red_n=KRI_RED_MONTHS,
)
(OUT / "dashboard.html").write_text(html, encoding="utf-8")
print(f"Done. Total loss {eur(total_loss)} | {len(first_ai)} AI alerts ({int(first_ai.caught_today.sum())} caught today) "
      f"| {len(contradicted)} of {green_total} Green ratings contradicted -> {OUT / 'dashboard.html'}")
