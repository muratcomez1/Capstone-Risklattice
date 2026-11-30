"""
Synthetic operational risk data for the capstone case:
a payment services fintech with ~180 employees.

ALL DATA IS SYNTHETIC. No real company, person or event is represented.

Risk taxonomy: three levels, supplied by the project author.
  Level 1 = Basel event type (1-7), Level 2 = category (e.g. 7.1), Level 3 = risk (e.g. 7.1.3).
  Every risk ID in the data is a Level 3 ID from this taxonomy.

Writes to ./data/:
  risk_taxonomy.csv          the three-level taxonomy the AI maps to
  rcsa_register.csv          subjective self-assessments (what owners think)
  loss_events.csv            backward-looking failures, free text, messy tags, ~40% unmapped
  kri_metrics.csv            monthly KRI telemetry
  forward_signals.csv        forward-looking change / external signals
  loss_events_labels.csv     answer key for evaluating the AI tagger (never give it to the model)

Three risk intelligence cases are embedded on purpose (see data/README.md).
Run:  python generate_synthetic_data.py   (fixed seed, same output every time)
"""
import csv
import os
import random
from datetime import date, timedelta

random.seed(2026)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(OUT, exist_ok=True)

MONTHS = ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05",
          "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
START, END = date(2025, 12, 1), date(2026, 11, 25)


def write_csv(name, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def rand_date(a=START, b=END):
    return a + timedelta(days=random.randint(0, (b - a).days))


# ---------------------------------------------------------------- taxonomy (3 levels)
LEVEL1 = {
    "1": "Internal Fraud", "2": "External Fraud", "3": "Employment Practices & Workplace Safety",
    "4": "Clients, Products, Business Practices & Compliance", "5": "Damage to Physical Assets",
    "6": "Business Disruption, IT Systems & Cyber Security", "7": "Execution, Delivery & Process Management",
}
LEVEL2 = {
    "1.1": "Unauthorized Activity & Theft/Fraud", "2.1": "Theft, Fraud & Systems Security",
    "3.1": "Employee Relations & Safe Environment", "4.1": "Data Privacy & Protection",
    "4.2": "Conduct & Customer Treatment", "4.3": "Regulatory Change",
    "4.4": "Legal, Governance & Regulatory Compliance", "4.5": "Financial Crime (AML / AFC)", "4.6": "Model Risk",
    "5.1": "Disasters & Other Events", "6.1": "System Availability & Business Continuity",
    "6.2": "Information & Cyber Security", "7.1": "Transaction Capture, Execution & Maintenance",
    "7.2": "Customer Intake, Documentation & Account Management", "7.3": "Vendors, Suppliers & Third-Party Risk",
}
LEVEL3 = [
    ("1.1.1", "Bribery & Corruption Risks", ""),
    ("1.1.2", "Asset Misappropriation / Embezzlement", ""),
    ("1.1.3", "Other Internal Fraud", "e.g. unauthorized trading, intentional misreporting of positions"),
    ("2.1.1", "Card Fraud", ""),
    ("2.1.2", "Transaction Related Fraud", ""),
    ("2.1.3", "Other External Fraud", "e.g. check/document forgery, identity theft, impersonation"),
    ("3.1.1", "Unfair Treatment of Employees", "e.g. discrimination, harassment, wrongful termination"),
    ("3.1.2", "Health & Workplace Safety Malpractices", ""),
    ("3.1.3", "Compensation, Benefit & Termination Disputes", ""),
    ("4.1.1", "Risk of Data Breaches", ""),
    ("4.1.2", "Violation of GDPR Rights & Data Protection Provisions", ""),
    ("4.2.1", "Failure on Transparency", ""),
    ("4.2.2", "Failure on Adequacy", "e.g. suitability and appropriateness failures"),
    ("4.2.3", "Failure on Fair Treatment", "e.g. aggressive sales, predatory lending"),
    ("4.2.4", "Customer Complaints Not Properly Handled", ""),
    ("4.3.1", "A Change in Laws and Regulations", ""),
    ("4.4.1", "Risk of Non-Conformity with Laws / Regulations", ""),
    ("4.4.2", "Invalidity and Incompleteness of Contractual Clauses", ""),
    ("4.4.3", "Violation of Independence of Control Functions", ""),
    ("4.4.4", "Failures in Mandatory Training Obligations", ""),
    ("4.4.5", "Improper Positioning of Employees", "e.g. unlicensed staff, conflicts of interest"),
    ("4.5.1", "Failures in AML / AFC Monitoring during Customer KYC", ""),
    ("4.5.2", "Failures in Customer Misconduct Prevention", "e.g. sanctions screening, transaction monitoring, market abuse"),
    ("4.6.1", "Inappropriate Selection, Implementation, or Use of a Model", ""),
    ("5.1.1", "Business Continuity - Damage to Physical Assets", "e.g. natural disasters, fire, vandalism, terrorism"),
    ("6.1.1", "API (Service) Availability & Continuity", ""),
    ("6.1.2", "Infrastructure Availability & Continuity", ""),
    ("6.1.3", "Assets Availability & Continuity", ""),
    ("6.2.1", "Risk of Assets Compromised via Malicious Code", ""),
    ("6.2.2", "Risk of Information Leakage or Exposure", ""),
    ("6.2.3", "Denial of Service Attacks", ""),
    ("6.2.4", "Misuse of Privileges", ""),
    ("7.1.1", "Data Entry, Maintenance & Loading Errors", ""),
    ("7.1.2", "Failed Mandatory Reporting Obligations", "regulatory / financial reporting"),
    ("7.1.3", "Accounting, Reconciliation & Settlement Errors", ""),
    ("7.2.1", "Missing or Incomplete Client Permissions / Disclaimers", ""),
    ("7.2.2", "Unapproved Access Given to Accounts / Incorrect Client Records", ""),
    ("7.3.1", "Outsourcing & Third-Party Vendor Failures", "e.g. DORA / EBA compliance"),
    ("7.3.2", "Vendor Disputes & SLA Breaches", ""),
]
RISK_IDS = [r for r, _, _ in LEVEL3]
risk_name = {r: n for r, n, _ in LEVEL3}
write_csv("risk_taxonomy.csv", [
    {"Risk_ID": r, "Risk_Name": n, "Level2_ID": r[:3], "Level2_Category": LEVEL2[r[:3]],
     "Level1_ID": r[0], "Basel_Event_Type": LEVEL1[r[0]], "Examples": ex}
    for r, n, ex in LEVEL3
])

PROCESSES = {
    "PROC-01": ("Merchant Onboarding (KYB)", "Compliance"),
    "PROC-02": ("Payment Processing & Payouts", "Operations"),
    "PROC-03": ("Chargebacks & Disputes", "Operations"),
    "PROC-04": ("Transaction Monitoring (AML)", "Compliance"),
    "PROC-05": ("Core Cloud Infrastructure", "IT"),
    "PROC-06": ("Identity & Access Management", "IT"),
    "PROC-07": ("Vendor & Outsourcing Management", "Procurement"),
    "PROC-08": ("Reconciliation & Safeguarding", "Finance"),
    "PROC-09": ("Customer Support", "Customer Support"),
    "PROC-10": ("HR Joiner / Mover / Leaver", "HR"),
    "PROC-11": ("Regulatory Reporting", "Finance"),
    "PROC-12": ("Fraud Prevention", "Risk"),
}

# ---------------------------------------------------------------- RCSA register
RESIDUAL = {"Effective": {"High": "Amber", "Medium": "Green", "Low": "Green"},
            "Partial": {"High": "Amber", "Medium": "Amber", "Low": "Green"},
            "Ineffective": {"High": "Red", "Medium": "Red", "Low": "Amber"}}
# process, risk, control id, control description, inherent, control effectiveness, last review
RCSA = [
    ("PROC-02", "7.1.3", "CTRL-01", "Four-eyes release of payout batches with automated duplicate check", "Medium", "Effective", "2025-12-10"),  # case 1
    ("PROC-02", "6.1.1", "CTRL-02", "Payment engine failover and monitoring", "High", "Effective", "2025-12-10"),
    ("PROC-02", "7.1.1", "CTRL-03", "Payout file validation before upload", "Medium", "Effective", "2025-12-10"),
    ("PROC-02", "7.3.1", "CTRL-04", "Partner bank SLA monitoring", "Medium", "Effective", "2025-12-10"),
    ("PROC-03", "7.1.1", "CTRL-05", "Dispute deadline tracker", "Medium", "Partial", "2025-12-12"),
    ("PROC-03", "2.1.2", "CTRL-06", "Friendly-fraud pattern review", "Medium", "Partial", "2025-12-12"),
    ("PROC-01", "4.5.1", "CTRL-07", "KYB checklist with UBO registry check", "High", "Partial", "2026-01-15"),
    ("PROC-01", "7.3.2", "CTRL-08", "KYC vendor performance review", "Medium", "Effective", "2026-01-15"),
    ("PROC-04", "4.5.2", "CTRL-09", "Alert triage within 10 days", "High", "Partial", "2026-01-15"),
    ("PROC-04", "4.4.4", "CTRL-10", "Annual AML training for analysts", "Medium", "Ineffective", "2026-01-15"),
    ("PROC-05", "6.1.2", "CTRL-11", "Monthly critical patch cycle and change approval board", "Medium", "Effective", "2025-11-28"),  # case 3
    ("PROC-05", "7.3.1", "CTRL-12", "Cloud provider exit and concentration assessment", "High", "Effective", "2025-11-28"),
    ("PROC-05", "6.2.2", "CTRL-13", "Cloud configuration scanning", "High", "Effective", "2025-11-28"),
    ("PROC-05", "7.1.2", "CTRL-14", "ICT incident classification and reporting procedure", "Medium", "Partial", "2025-11-28"),
    ("PROC-06", "6.2.4", "CTRL-15", "Role-based access provisioning via IAM tool", "Medium", "Effective", "2025-11-28"),  # case 2
    ("PROC-06", "6.2.2", "CTRL-16", "Privileged access logging", "High", "Partial", "2025-11-28"),
    ("PROC-10", "6.2.4", "CTRL-17", "HR leaver notification to IT within 24h", "Low", "Effective", "2026-02-03"),  # case 2
    ("PROC-10", "3.1.3", "CTRL-18", "Termination process with HR legal review", "Medium", "Partial", "2026-02-03"),
    ("PROC-08", "6.2.4", "CTRL-19", "Segregation of duties in finance system", "Low", "Effective", "2026-02-10"),  # case 2
    ("PROC-08", "7.1.3", "CTRL-20", "Daily safeguarding reconciliation sign-off", "Medium", "Effective", "2026-02-10"),
    ("PROC-11", "7.1.2", "CTRL-21", "Regulatory reporting calendar and second review", "Medium", "Partial", "2026-02-10"),
    ("PROC-11", "4.3.1", "CTRL-22", "Regulatory change monitoring", "Low", "Effective", "2026-02-10"),
    ("PROC-12", "2.1.1", "CTRL-23", "Real-time fraud scoring rules", "High", "Partial", "2026-01-20"),
    ("PROC-12", "6.1.1", "CTRL-24", "Fraud engine availability monitoring", "Medium", "Effective", "2026-01-20"),
    ("PROC-09", "4.1.1", "CTRL-25", "Data handling training and email DLP", "Medium", "Partial", "2026-01-22"),
    ("PROC-09", "2.1.3", "CTRL-26", "Caller verification for account changes", "Medium", "Effective", "2026-01-22"),
    ("PROC-09", "4.2.4", "CTRL-27", "Complaint handling within deadlines", "Low", "Effective", "2026-01-22"),
    ("PROC-07", "7.3.1", "CTRL-28", "Annual critical vendor review", "High", "Partial", "2026-02-17"),
    ("PROC-07", "4.4.2", "CTRL-29", "Contract review against DORA outsourcing requirements", "Medium", "Partial", "2026-02-17"),
    ("PROC-07", "6.2.4", "CTRL-30", "Vendor and contractor access expiry dates", "Low", "Effective", "2026-02-17"),  # case 2
]
rcsa_rows = []
for i, (p, r, c, cdesc, inh, eff, rev) in enumerate(RCSA, 1):
    rcsa_rows.append({
        "RCSA_ID": f"RCSA-{i:03d}", "Department": PROCESSES[p][1], "Process_ID": p, "Process_Name": PROCESSES[p][0],
        "Risk_ID": r, "Risk_Name": risk_name[r], "Basel_Event_Type": LEVEL1[r[0]], "Control_ID": c,
        "Control_Description": cdesc, "Inherent_Risk": inh, "Control_Effectiveness": eff,
        "Residual_Risk": RESIDUAL[eff][inh], "Last_Review_Date": rev,
    })
write_csv("rcsa_register.csv", rcsa_rows)

# ---------------------------------------------------------------- loss events
events = []  # (date, dept, process, text, loss, near_miss, tag, mapped, true_risk, scenario)

# Case 1: "green-washing" blind spot. PROC-02 / 7.1.3 rated Green, 18 duplicate payouts = EUR 145,000 in 6 months.
C1_TEXT = [
    "Payout batch retried after timeout, {n} merchant payouts sent twice. Recovery requested.",
    "duplicate SEPA credit to merchant {m} - batch reprocessed by mistake",
    "Merchant {m} called: received settlement twice this week. Ops confirmed double payout.",
    "batch file uploaded 2x to partner bank, {n} payouts doubled, partial recall only",
    "Retry job ran on already-settled batch -> double payout, recall in progress",
    "Settlement for merchant {m} paid twice (manual re-trigger after error msg)",
    "payout engine restart caused re-send of yesterday's file, {n} items",
    "Double payment found in recon, merchant {m}, funds not returned yet",
    "Ops re-released payouts thinking first run failed. {n} duplicates.",
]
C1_TAGS = ["Ops error", "payments", "Misc", "", "operations", "Payout issue", "ops - manual", "Other"]
amounts = [random.uniform(2500, 15000) for _ in range(18)]
scale = 145000 / sum(amounts)
amounts = [round(a * scale, 2) for a in amounts]
amounts[-1] = round(145000 - sum(amounts[:-1]), 2)
for i, amt in enumerate(amounts):
    d = rand_date(date(2026, 6, 1), date(2026, 11, 25))
    text = random.choice(C1_TEXT).format(n=random.randint(3, 40), m=f"M-{random.randint(10000, 99999)}")
    mapped = "" if i < 13 else ("7.1.1" if i < 15 else "7.1.3")  # 13 unmapped, 2 mis-mapped, 3 right
    events.append((d, "Operations", "PROC-02", text, amt, "No", random.choice(C1_TAGS), mapped, "7.1.3", "case1_greenwashing"))

# Case 2: recurring access-right near misses across IT, HR, Finance (EUR 0-500 each) -> 6.2.4 Misuse of Privileges.
C2_TEXT = {
    "IT": ["employee locked out after role change, had to re-request 3 groups",
           "contractor access still active 2 weeks after contract end",
           "wrong permission group assigned to new joiner (admin instead of read)",
           "service account password shared in team chat, rotated",
           "user in two conflicting roles after transfer, found by chance"],
    "HR": ["leaver still had HR portal access on day 5",
           "mover kept old team folder access after transfer to Sales",
           "new joiner started without laptop access, temp shared login used",
           "intern given access to salary sheet by mistake, removed same day"],
    "Finance": ["ex-employee account could still approve payments in ERP (not used)",
                "finance analyst could create and approve vendor (SoD gap)",
                "temporary access to treasury portal never removed",
                "shared login for bank portal discovered during audit prep"],
}
C2_TAGS = ["IT ticket", "HR process", "access", "user admin", "Other", "", "IT", "audit finding"]
C2_WRONG = ["3.1.1", "7.1.2", "4.1.1", "7.1.3", "6.1.2"]
c2_depts = ["IT"] * 11 + ["HR"] * 7 + ["Finance"] * 7
random.shuffle(c2_depts)
for i, dept in enumerate(c2_depts):
    d = rand_date(date(2026, 1, 1) if i < 8 else date(2026, 6, 1), END)  # frequency builds over the year
    loss = 0.0 if i % 5 != 0 and i % 3 != 0 else round(random.uniform(50, 500), 2)
    proc = {"IT": "PROC-06", "HR": "PROC-10", "Finance": "PROC-08"}[dept]
    mapped = "" if i < 20 else C2_WRONG[i - 20]
    events.append((d, dept, proc, random.choice(C2_TEXT[dept]), loss, "Yes" if loss == 0 else "No",
                   random.choice(C2_TAGS), mapped, "6.2.4", "case2_access_cluster"))

# Case 3 support: small infrastructure incidents on PROC-05 while the patch backlog grows -> 6.1.2.
C3_TEXT = ["Latency spike on core ledger API 18 min, unpatched node suspected",
           "Patch window postponed again due to release freeze",
           "Node restart needed after memory leak (known bug, fix in pending patch)",
           "Monitoring alert: TLS library on 4 hosts out of support"]
for t in C3_TEXT:
    d = rand_date(date(2026, 8, 15), END)
    loss = 0.0 if "postponed" in t or "out of support" in t else round(random.uniform(800, 4000), 2)
    events.append((d, "IT", "PROC-05", t, loss, "Yes" if loss == 0 else "No", random.choice(["infra", "IT", ""]),
                   "" if random.random() < 0.5 else "6.1.2", "6.1.2", "case3_systemic_support"))

# Background events. Each template carries its own Level 3 risk ID.
BG = {
    "fraud": ("Risk", "PROC-12", [
        ("account takeover on merchant dashboard, payout IBAN changed by fraudster", "2.1.3"),
        ("card testing attack, {n} small auths before block", "2.1.1"),
        ("phishing: customer credentials used to move funds", "2.1.2"),
        ("fraud ring used stolen cards on 3 new merchants", "2.1.1")],
        (2000, 30000), ["fraud", "External fraud", "Fraud - card", "ATO"], 14),
    "kyb": ("Compliance", "PROC-01", [
        ("merchant onboarded without UBO registry check", "4.5.1"),
        ("shell company detected 3 months after onboarding", "4.5.1"),
        ("KYB file missing proof of address, merchant already live", "4.5.1"),
        ("prohibited goods found on merchant website after go-live", "4.5.2")],
        (0, 20000), ["KYB", "onboarding", "compliance", "KYC/KYB"], 7),
    "ict": ("IT", "PROC-05", [
        ("API gateway down {n} min, merchants could not create payments", "6.1.1"),
        ("database failover took longer than RTO", "6.1.2"),
        ("failed deployment rolled back after 25 min outage", "6.1.1"),
        ("DNS misconfiguration caused partial outage", "6.1.2")],
        (1000, 25000), ["outage", "IT incident", "P1", "infra"], 8),
    "vendor": ("Procurement", "PROC-07", [
        ("card processor outage {n} min, SLA credits claimed", "7.3.1"),
        ("KYC vendor response times breached SLA for a week", "7.3.2"),
        ("cloud vendor maintenance not announced, brief disruption", "7.3.1"),
        ("partner bank file delivery late, payouts delayed", "7.3.1")],
        (500, 40000), ["vendor", "3rd party", "outsourcing", "supplier"], 7),
    "aml": ("Compliance", "PROC-04", [
        ("SAR filed after deadline due to backlog", "4.5.2"),
        ("alert closed without review, found in QA", "4.5.2"),
        ("monitoring rule disabled after release, {n} days no alerts", "4.5.2")],
        (0, 15000), ["AML", "TM", "fin crime", "compliance"], 6),
    "recon": ("Finance", "PROC-08", [
        ("safeguarding recon break, shortfall covered next day", "7.1.3"),
        ("unmatched items in settlement account older than 5 days", "7.1.3"),
        ("ledger vs bank difference after FX revaluation", "7.1.3")],
        (0, 12000), ["recon", "finance", "safeguarding", "accounting"], 7),
    "chargeback": ("Operations", "PROC-03", [
        ("chargeback deadline missed, case auto-lost", "7.1.1"),
        ("representment sent without delivery proof", "7.1.1"),
        ("dispute accepted by mistake though merchant had evidence", "7.1.1")],
        (300, 6000), ["chargeback", "disputes", "CB", "ops"], 9),
    "reporting": ("Finance", "PROC-11", [
        ("fraud statistics report submitted late", "7.1.2"),
        ("wrong figure in quarterly report, resubmitted", "7.1.2"),
        ("incident report to supervisor sent after internal deadline", "7.1.2")],
        (0, 5000), ["reporting", "regulatory", "reg report", "finance"], 5),
    "privacy": ("Customer Support", "PROC-09", [
        ("email with customer data sent to wrong merchant", "4.1.1"),
        ("support agent shared transaction list with unverified caller", "4.1.1"),
        ("CSV export with personal data uploaded to public folder", "4.1.1")],
        (0, 8000), ["GDPR", "data breach", "privacy", "support"], 6),
    "internal_fraud": ("Finance", "PROC-08", [
        ("employee redirected a merchant refund to own account", "1.1.2"),
        ("staff member approved own expense claim above limit", "1.1.2")],
        (500, 9000), ["HR", "finance", "misconduct", "other"], 4),
    "payments": ("Operations", "PROC-02", [
        ("payout sent to wrong IBAN after manual edit", "7.1.1"),
        ("late payout due to cut-off missed", "7.1.3")],
        (200, 9000), ["payments", "ops", "payout issue"], 5),
}
for group, (dept, proc, templates, (lo, hi), tags, n) in BG.items():
    for _ in range(n):
        near = random.random() < 0.15
        loss = 0.0 if near else round(random.uniform(max(lo, 100), hi), 2)
        tmpl, rid = random.choice(templates)
        text = tmpl.format(n=random.randint(5, 120))
        mapped = "" if random.random() < 0.30 else (rid if random.random() < 0.85 else random.choice(RISK_IDS))
        events.append((rand_date(), dept, proc, text, loss, "Yes" if near else "No", random.choice(tags), mapped, rid, "background"))

events.sort(key=lambda e: e[0])
loss_rows, label_rows = [], []
for i, (d, dept, proc, text, loss, near, tag, mapped, true_risk, scen) in enumerate(events, 1):
    eid = f"EVT-{i:04d}"
    loss_rows.append({"Event_ID": eid, "Date": d.isoformat(), "Department": dept, "Raw_Incident_Description": text,
                      "Financial_Loss_EUR": f"{loss:.2f}", "Near_Miss_Flag": near, "Manual_Category_Tag": tag,
                      "Mapped_Risk_ID": mapped if mapped else "Unclassified"})
    label_rows.append({"Event_ID": eid, "True_Risk_ID": true_risk, "True_Process_ID": proc, "Scenario": scen})
write_csv("loss_events.csv", loss_rows)
write_csv("loss_events_labels.csv", label_rows)

# ---------------------------------------------------------------- KRIs
# id, process, risk, name, green max, red min, monthly status pattern (Dec..Nov)
G, A, R = "Green", "Amber", "Red"
KRIS = [
    ("KRI-01", "PROC-02", "7.1.3", "Payment exceptions per 10k payouts", 3, 6, [G, G, G, G, G, G, A, A, G, A, A, A]),
    ("KRI-02", "PROC-05", "6.1.2", "Critical patch backlog (days)", 14, 30, [G, G, G, G, G, G, A, A, A, R, R, R]),
    ("KRI-03", "PROC-05", "6.1.2", "Unplanned downtime (minutes per month)", 60, 180, [G, G, A, G, G, G, G, G, G, G, A, A]),
    ("KRI-04", "PROC-06", "6.2.4", "Leaver accounts active > 24h (count)", 2, 6, [G, G, G, G, A, G, G, A, G, A, A, A]),
    ("KRI-05", "PROC-06", "6.2.4", "Access recertifications overdue (%)", 5, 15, [G, G, G, G, G, G, A, A, A, A, A, A]),
    ("KRI-06", "PROC-01", "4.5.1", "KYB files open > 30 days (%)", 5, 10, [A, A, G, R, A, G, G, A, G, G, A, G]),
    ("KRI-07", "PROC-04", "4.5.2", "AML alerts older than 30 days (count)", 100, 300, [R, R, R, R, A, A, A, G, G, G, G, G]),
    ("KRI-08", "PROC-07", "7.3.1", "Critical vendors without tested exit plan (count)", 1, 4, [A] * 12),
    ("KRI-09", "PROC-12", "2.1.1", "Card fraud rate (basis points)", 6, 10, [G, A, G, G, A, A, R, A, G, A, G, G]),
    ("KRI-10", "PROC-03", "7.1.1", "Chargebacks per 1,000 transactions", 5, 9, [G, G, G, G, G, G, G, A, A, G, G, G]),
]
kri_rows = []
for kid, proc, rid, name, gmax, rmin, pattern in KRIS:
    for m, status in zip(MONTHS, pattern):
        if status == G:
            v = gmax * random.uniform(0.3, 0.95)
        elif status == A:
            v = gmax + (rmin - gmax) * random.uniform(0.1, 0.9)
        else:
            v = rmin * random.uniform(1.05, 1.6)
        if kid == "KRI-02" and status == R:  # backlog keeps growing month after month
            v = {"2026-09": 34, "2026-10": 41, "2026-11": 52}[m]
        kri_rows.append({"KRI_ID": kid, "Month": m, "Department": PROCESSES[proc][1], "Process_ID": proc, "Risk_ID": rid,
                         "KRI_Name": name, "Current_Value": round(v, 1), "Threshold_Green": gmax, "Threshold_Red": rmin,
                         "Status": status})
write_csv("kri_metrics.csv", kri_rows)

# ---------------------------------------------------------------- forward signals
SIG = [
    # case 3: converges with KRI-02 red for 3 months
    ("2026-11-24", "IT_Change_Ticket", "PROC-05", "Cloud vendor deprecates ledger API v1 on 24 Dec. Migration of core ledger integration to v2 scheduled for 22 Dec, during the peak payout period.", "30_Days"),
    ("2026-11-10", "Vendor_Audit", "PROC-05", "Cloud vendor audit report: customer-side patching of managed nodes flagged as overdue on 6 hosts.", "30_Days"),
    # case 1 support
    ("2026-11-18", "Customer_Complaint_Spike", "PROC-02", "Complaints mentioning 'paid twice' or 'double settlement' up 3x week on week.", "30_Days"),
    ("2026-11-05", "IT_Change_Ticket", "PROC-02", "Payout engine retry logic to be changed to auto-retry on timeout. No idempotency check in scope.", "30_Days"),
    # case 2 support
    ("2026-10-28", "IT_Change_Ticket", "PROC-10", "New HR system go-live planned in February. Role mapping to the IAM tool not defined yet.", "90_Days"),
    ("2026-11-12", "Vendor_Audit", "PROC-06", "External IT audit planning memo: access recertification and leaver process in scope for Q1.", "90_Days"),
    # other signals
    ("2026-09-15", "Regulatory_Change", "PROC-11", "Supervisor announces thematic review of ICT incident reporting quality for payment institutions next year.", "90_Days"),
    ("2026-10-02", "Regulatory_Change", "PROC-07", "Updated register of information template must be used for the next annual submission.", "90_Days"),
    ("2026-10-20", "Vendor_Audit", "PROC-07", "KYC vendor SOC 2 report shows two exceptions in change management.", "90_Days"),
    ("2026-11-03", "Customer_Complaint_Spike", "PROC-09", "Complaints about slow account-change verification up 40%.", "30_Days"),
    ("2026-08-12", "IT_Change_Ticket", "PROC-12", "Fraud rule engine upgrade planned; rules to be re-imported manually.", "30_Days"),
    ("2026-09-30", "Regulatory_Change", "PROC-04", "Internal policy update: AML alert review deadline shortened from 30 to 20 days.", "90_Days"),
]
TEMPLATES = [
    ("IT_Change_Ticket", ["Routine OS patching wave for {p} systems planned.", "Release of minor UI changes for {p}.",
                          "Certificate renewal for {p} services scheduled.", "Database index maintenance for {p}."]),
    ("Customer_Complaint_Spike", ["Slight increase in complaints about {p} response times.", "Complaint volume for {p} back to normal after short spike."]),
    ("Vendor_Audit", ["Annual vendor review for {p} completed, no major findings.", "Vendor questionnaire for {p} returned late."]),
    ("Regulatory_Change", ["Consultation paper relevant to {p} published; impact assessment pending.", "Minor guidance update affecting {p} documentation."]),
]
sig_rows = [{"Signal_ID": "", "Date": d, "Source_Type": s, "Process_ID": p, "Signal_Summary": t, "Predicted_Impact_Horizon": h}
            for d, s, p, t, h in SIG]
for _ in range(28):
    s, texts = random.choice(TEMPLATES)
    p = random.choice(list(PROCESSES))
    sig_rows.append({"Signal_ID": "", "Date": rand_date(date(2026, 6, 1), END).isoformat(), "Source_Type": s, "Process_ID": p,
                     "Signal_Summary": random.choice(texts).format(p=PROCESSES[p][0]),
                     "Predicted_Impact_Horizon": random.choice(["30_Days", "90_Days"])})
sig_rows.sort(key=lambda r: r["Date"])
for i, r in enumerate(sig_rows, 1):
    r["Signal_ID"] = f"SIG-{i:03d}"
write_csv("forward_signals.csv", sig_rows)

print(f"taxonomy: {len(LEVEL3)} risks | rcsa_register: {len(rcsa_rows)} | loss_events: {len(loss_rows)} | "
      f"kri_metrics: {len(kri_rows)} | forward_signals: {len(sig_rows)}")
