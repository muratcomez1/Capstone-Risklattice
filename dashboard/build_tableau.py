"""
Build the Tableau workbook dashboard/dashboard.twbx from the metrics.

Run after build_dashboard.py:
    python dashboard/build_tableau.py

What it does
  1. Writes small, Tableau-ready CSVs to dashboard/tableau_data/
     (one file per dashboard element, display text already formatted).
  2. Writes a Tableau workbook (.twb, XML) with 5 worksheets and 1 dashboard.
  3. Packages both into dashboard/dashboard.twbx (a zip Tableau opens directly).

Open dashboard.twbx in Tableau Desktop (or Tableau Public). If Tableau asks to
upgrade the file, accept and save.
"""
import csv
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MET = ROOT / "dashboard" / "metrics"
OUT = ROOT / "dashboard" / "tableau_data"
TWBX = ROOT / "dashboard" / "dashboard.twbx"
DASH_NAME = "Operational Risk Intelligence"


def k(eur):
    return f"€{eur / 1000:,.0f}K"


# ---------------------------------------------------------------- STEP 1: data
def prepare_data():
    OUT.mkdir(exist_ok=True)
    kpi = pd.read_csv(MET / "kpis.csv").set_index("metric").value
    conc = pd.read_csv(MET / "concentration_by_risk.csv")
    alerts = pd.read_csv(MET / "backtest_alerts.csv")
    rcsa = pd.read_csv(MET / "rcsa_vs_evidence.csv")
    kri = pd.read_csv(ROOT / "data" / "kri_metrics.csv")

    top = conc[conc.Risk_ID != "Unclassified"].iloc[0]
    systemic = alerts[alerts.rule == "Systemic early warning"]
    lead = f"{int(systemic.lead_time_days.iloc[0])} days" if len(systemic) else "n/a"

    acc_value, acc_note = "n/a", "run the n8n workflow first"
    ai_file = ROOT / "data" / "ai_tagged_events.csv"
    if ai_file.exists():
        ai = pd.read_csv(ai_file)
        lab = pd.read_csv(ROOT / "data" / "loss_events_labels.csv")
        ev = pd.read_csv(ROOT / "data" / "loss_events.csv")[["Event_ID", "Mapped_Risk_ID"]]
        m = ai.merge(lab, on="Event_ID").merge(ev, on="Event_ID")
        ok = (m.AI_Risk_ID == m.True_Risk_ID).sum()
        today_ok = (m.Mapped_Risk_ID == m.True_Risk_ID).sum()
        acc_value = f"{ok / len(m):.0%}"
        acc_note = f"{ok}/{len(m)} risks right" + (f" (today's tags {today_ok / len(m):.0%})" if today_ok is not None else "")

    n_events = int(kpi["Unclassified events"] / kpi["Unclassified events share"])
    kpis = [
        ("1 Net operational loss (12 months)", k(kpi["Net operational loss (12 months)"]),
         f"{kpi['Appetite used']:.0%} of the €1M loss appetite (assumption)"),
        ("2 Loss events not linked to any risk today", f"{int(kpi['Unclassified events'])} of {n_events} ({kpi['Unclassified events share']:.0%})",
         f"{k(kpi['Unclassified loss'])} of loss invisible to the risk register"),
        ("3 Largest risk share after AI tagging", f"{top.share_after:.0%}",
         f"{top.Risk_ID} {top.risk_name}: {top.share_before:.0%} with today's tags; limit 20%"),
        ("4 Green RCSA ratings contradicted", f"{int(kpi['Green RCSA ratings contradicted by evidence'])} of {int(kpi['Green RCSA ratings'])}",
         "Losses or red KRIs say otherwise"),
        ("5 Early warnings in the backtest", f"{int(kpi['AI early warnings (first alerts)'])} vs {int(kpi['Of those, also raised by today' + chr(39) + 's process'])}",
         "Joined data with AI tags vs today's process, Dec 2025 - Nov 2026"),
        ("6 Lead time of the systemic warning", lead,
         "Patch backlog KRI red + ledger API migration, before predicted impact"),
        ("7 AI tagging accuracy (n8n)", acc_value, acc_note + "; a person reviews every tag"),
    ]
    pd.DataFrame(kpis, columns=["Metric", "Value", "Context"]).to_csv(OUT / "kpi_cards.csv", index=False)

    c = conc[conc.Risk_ID != "Unclassified"].head(8)
    c = pd.concat([c, conc[conc.Risk_ID == "Unclassified"]])
    rows = []
    for i, r in enumerate(c.itertuples(), 1):
        label = f"{i} | {r.Risk_ID} {r.risk_name}" if r.Risk_ID != "Unclassified" else f"{i} | Unclassified (no risk)"
        rows.append((label, "Today's manual tags", round(r.share_before * 100, 1)))
        rows.append((label, "AI tags", round(r.share_after * 100, 1)))
    pd.DataFrame(rows, columns=["Risk", "Tags", "Share"]).to_csv(OUT / "concentration.csv", index=False)

    p = kri[kri.KRI_ID == "KRI-02"].sort_values("Month")
    rows = [(r.Month, "Critical patch backlog (days)", float(r.Current_Value)) for r in p.itertuples()]
    rows += [(r.Month, "Red threshold", float(r.Threshold_Red)) for r in p.itertuples()]
    pd.DataFrame(rows, columns=["Month", "Series", "Value"]).to_csv(OUT / "kri_patch_backlog.csv", index=False)

    rows = []
    for i, r in enumerate(alerts.sort_values("month_end").itertuples(), 1):
        first = pd.Timestamp(r.month_end).strftime("%b %Y")
        if r.rule == "Systemic early warning":
            after = f"Impact predicted {pd.Timestamp(r.impact_date):%d %b %Y} ({int(r.lead_time_days)} days ahead)"
        else:
            after = f"{k(r.loss_after)} net loss after the alert"
        today = "Not raised" if not r.caught_today else f"Raised {pd.Timestamp(r.today_date):%b %Y}"
        rows.append((f"{i} {r.rule}: {r.risk} {r.risk_name}", first, r.evidence, today, after))
    pd.DataFrame(rows, columns=["Alert", "First_alert", "Evidence", "Today", "After"]).to_csv(OUT / "backtest.csv", index=False)

    g = rcsa[rcsa.Residual_Risk == "Green"].copy()
    g["Verdict"] = g.contradicted.map(lambda v: "Contradicted" if str(v) == "True" else "Consistent")
    g = g.sort_values(["Verdict", "net_loss"], ascending=[False, False])
    rows = [(f"{r.RCSA_ID} {r.Process_Name} / {r.Risk_ID} {r.Risk_Name}",
             f"{int(r.events)} events, {k(r.net_loss)}, {int(r.red_kri_months)} red KRI months", r.Verdict)
            for r in g.itertuples()]
    pd.DataFrame(rows, columns=["RCSA_row", "Evidence", "Verdict"]).to_csv(OUT / "rcsa_check.csv", index=False)


# --------------------------------------------------------------- STEP 2: XML
# Each data source: (id, file, [(column, datatype, role, type, caption)])
SOURCES = {
    "kpi": ("kpi_cards", [("Metric", "string", "Metric"), ("Value", "string", "Value"), ("Context", "string", "Context")]),
    "conc": ("concentration", [("Risk", "string", "Risk"), ("Tags", "string", "Tags"), ("Share", "real", "Share of net loss (%)")]),
    "kri": ("kri_patch_backlog", [("Month", "string", "Month"), ("Series", "string", "Series"), ("Value", "real", "Days")]),
    "bt": ("backtest", [("Alert", "string", "Alert"), ("First_alert", "string", "First AI alert"), ("Evidence", "string", "Evidence"),
                        ("Today", "string", "Today's process"), ("After", "string", "After the alert")]),
    "rcsa": ("rcsa_check", [("RCSA_row", "string", "Green RCSA rating"), ("Evidence", "string", "Evidence (12 months)"),
                            ("Verdict", "string", "Verdict")]),
}


def ds_name(key):
    return f"federated.{key}0"


def col_def(name, dtype, caption):
    role, typ = ("measure", "quantitative") if dtype == "real" else ("dimension", "nominal")
    return f"<column caption={quoteattr(caption)} datatype='{dtype}' name='[{name}]' role='{role}' type='{typ}' />"


def datasource_xml(key):
    file, cols = SOURCES[key]
    remote = "".join(f"<column datatype='{d}' name='{n}' ordinal='{i}' />" for i, (n, d, _) in enumerate(cols))
    return f"""
    <datasource caption='{file}' inline='true' name='{ds_name(key)}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='{file}' name='textscan.{key}0'>
            <connection class='textscan' directory='Data/tableau_data' filename='{file}.csv' password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='textscan.{key}0' name='{file}.csv' table='[{file}#csv]' type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>{remote}</columns>
        </relation>
      </connection>
      <aliases enabled='yes' />
      {''.join(col_def(n, d, c) for n, d, c in cols)}
      <layout dim-ordering='alphabetic' dim-percentage='0.5' measure-ordering='alphabetic' measure-percentage='0.4' show-structure='true' />
    </datasource>"""


def inst(key, col, kind="dim"):
    if kind == "sum":
        return f"[{ds_name(key)}].[sum:{col}:qk]"
    return f"[{ds_name(key)}].[none:{col}:nk]"


def worksheet_xml(title_sheet, key, rows, cols, mark, encodings, title):
    file, coldefs = SOURCES[key]
    used = set()
    for expr in rows + cols + [c for _, c in encodings]:
        used.add(expr)
    defs, insts = [], []
    for n, d, c in coldefs:
        dim, meas = inst(key, n), inst(key, n, "sum")
        if dim in used or meas in used:
            defs.append(col_def(n, d, c))
        if dim in used:
            insts.append(f"<column-instance column='[{n}]' derivation='None' name='[none:{n}:nk]' pivot='key' type='nominal' />")
        if meas in used:
            insts.append(f"<column-instance column='[{n}]' derivation='Sum' name='[sum:{n}:qk]' pivot='key' type='quantitative' />")
    shelf = lambda xs: f"({' / '.join(xs)})" if len(xs) > 1 else (xs[0] if xs else "")
    enc = "".join(f"<{e} column='{c}' />" for e, c in encodings)
    rows_x = f"<rows>{shelf(rows)}</rows>" if rows else "<rows />"
    cols_x = f"<cols>{shelf(cols)}</cols>" if cols else "<cols />"
    return f"""
    <worksheet name={quoteattr(title_sheet)}>
      <layout-options>
        <title>
          <formatted-text>
            <run bold='true'>{escape(title)}</run>
          </formatted-text>
        </title>
      </layout-options>
      <table>
        <view>
          <datasources>
            <datasource caption='{file}' name='{ds_name(key)}' />
          </datasources>
          <datasource-dependencies datasource='{ds_name(key)}'>
            {''.join(defs)}
            {''.join(insts)}
          </datasource-dependencies>
          <aggregation value='true' />
        </view>
        <style />
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view>
              <breakdown value='auto' />
            </view>
            <mark class='{mark}' />
            <encodings>{enc}</encodings>
          </pane>
        </panes>
        {rows_x}
        {cols_x}
      </table>
    </worksheet>"""


SHEETS = [
    ("Key metrics", "kpi", [inst("kpi", "Metric"), inst("kpi", "Value")], [], "Text",
     [("text", inst("kpi", "Context"))], "Seven metrics for the CEO"),
    ("Hidden concentration", "conc", [inst("conc", "Risk"), inst("conc", "Tags")], [inst("conc", "Share", "sum")], "Bar",
     [("color", inst("conc", "Tags")), ("text", inst("conc", "Share", "sum"))],
     "Hidden concentration: share of net loss by risk, today's tags vs AI tags (limit 20%)"),
    ("Patch backlog KRI", "kri", [inst("kri", "Value", "sum")], [inst("kri", "Month")], "Line",
     [("color", inst("kri", "Series"))],
     "Systemic warning: patch backlog red since Sep; ledger API migration announced 24 Nov (SIG-039)"),
    ("Backtest alerts", "bt", [inst("bt", "Alert"), inst("bt", "First_alert"), inst("bt", "Today"), inst("bt", "Evidence")], [], "Text",
     [("text", inst("bt", "After"))], "Backtest: when the AI would have raised the alarm (90-day window, no look-ahead)"),
    ("RCSA vs evidence", "rcsa", [inst("rcsa", "RCSA_row"), inst("rcsa", "Evidence")], [], "Text",
     [("text", inst("rcsa", "Verdict")), ("color", inst("rcsa", "Verdict"))], "Green RCSA ratings checked against losses and KRIs"),
]

CARDS = """<cards>
        <edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge>
        <edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' /></strip></edge>
      </cards>"""


def dashboard_xml():
    # x, y, w, h in 1/100000 of the dashboard
    z = [
        ("Key metrics", 0, 6000, 42000, 36000),
        ("Hidden concentration", 42000, 6000, 58000, 36000),
        ("Patch backlog KRI", 0, 42000, 42000, 27000),
        ("Backtest alerts", 42000, 42000, 58000, 27000),
        ("RCSA vs evidence", 0, 69000, 100000, 27000),
    ]
    zones = "".join(f"<zone h='{h}' id='{i}' name={quoteattr(n)} w='{w}' x='{x}' y='{y}' />"
                    for i, (n, x, y, w, h) in enumerate(z, start=3))
    title = escape(f"{DASH_NAME}: payment services fintech, ~180 employees (synthetic data, Dec 2025 - Nov 2026)")
    foot = escape("AI tags: n8n + gpt-4o-mini, every tag reviewed by a person. Loss appetite and limits are assumptions. Source: github repo, data/ and dashboard/metrics/.")
    return f"""
  <dashboards>
    <dashboard name={quoteattr(DASH_NAME)}>
      <style />
      <size maxheight='1000' maxwidth='1500' minheight='1000' minwidth='1500' sizing-mode='fixed' />
      <zones>
        <zone h='100000' id='1' type='layout-basic' w='100000' x='0' y='0'>
          <zone h='6000' id='2' type='text' w='100000' x='0' y='0'>
            <formatted-text>
              <run bold='true' fontsize='16'>{title}</run>
            </formatted-text>
          </zone>
          {zones}
          <zone h='4000' id='9' type='text' w='100000' x='0' y='96000'>
            <formatted-text>
              <run fontsize='9'>{foot}</run>
            </formatted-text>
          </zone>
        </zone>
      </zones>
    </dashboard>
  </dashboards>"""


def windows_xml():
    ws = "".join(f"""
    <window class='worksheet' name={quoteattr(s[0])}>
      {CARDS}
    </window>""" for s in SHEETS)
    vps = "".join(f"<viewpoint name={quoteattr(s[0])} />" for s in SHEETS)
    return f"""
  <windows source-height='30'>{ws}
    <window class='dashboard' maximized='true' name={quoteattr(DASH_NAME)}>
      <viewpoints>{vps}</viewpoints>
      <active id='-1' />
    </window>
  </windows>"""


def workbook_xml():
    return f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook source-build='2020.1.0 (20201.20.0220.1206)' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <datasources>{''.join(datasource_xml(k) for k in SOURCES)}
  </datasources>
  <worksheets>{''.join(worksheet_xml(*s) for s in SHEETS)}
  </worksheets>{dashboard_xml()}{windows_xml()}
</workbook>
"""


# -------------------------------------------------------------- STEP 3: pack
def main():
    prepare_data()
    twb = workbook_xml()
    import xml.dom.minidom
    xml.dom.minidom.parseString(twb.encode("utf-8"))  # fails loudly if the XML is malformed
    (ROOT / "dashboard" / "dashboard.twb").write_text(twb, encoding="utf-8")
    with zipfile.ZipFile(TWBX, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("dashboard.twb", twb)
        for f in sorted(OUT.glob("*.csv")):
            z.write(f, f"Data/tableau_data/{f.name}")
    (ROOT / "dashboard" / "dashboard.twb").unlink()
    print(f"Saved {TWBX.relative_to(ROOT)} ({len(SHEETS)} sheets + 1 dashboard); data in {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
