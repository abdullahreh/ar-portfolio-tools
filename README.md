# AR Portfolio Tools

Three production-grade AI tools built independently using Claude Code, designed around real workflows in PE portfolio monitoring.

---

## Projects

### 1. Portfolio KPI Dashboard
**`/dashboard/index.html`**

A live, browser-based portfolio monitoring dashboard showing KPIs across 5 portfolio companies. No backend, no install — open the file and it works.

**Shows:** Total portfolio EV, aggregate revenue, EBITDA margins, YoY growth vs budget, sector composition, company-level detail table with status flags.

**Run it:** Double-click `dashboard/index.html`

**Deploy to GitHub Pages (free live URL):**
1. Create a GitHub repo → upload `index.html` → Settings → Pages → Deploy from main
2. Live at: `https://YOUR-USERNAME.github.io/ar-portfolio-tools`

---

### 2. Financial Data Reconciliation Agent
**`/reconciliation-agent/portfolio_reconcile.py`**

Automates variance detection between portfolio company reported figures and model/budget. Takes two CSVs, compares every metric, flags anything above your threshold, outputs a colour-coded Excel report.

**Setup (one time):**
```bash
cd reconciliation-agent
pip install -r requirements.txt
```

**Run:**
```bash
python portfolio_reconcile.py \
  --reported  sample_data/portfolio_reported.csv \
  --model     sample_data/portfolio_model.csv \
  --output    reconciliation_output.xlsx \
  --threshold 2.0
```

**What you get:**
- Terminal summary: which companies flagged, which metrics, exact variance %
- Excel report: two tabs — full detail (colour-coded) + executive summary

---

### 3. Market Intelligence Agent
**`/market-intelligence-agent/market_intelligence_agent.py`**

Autonomous agent that monitors news across PE-relevant verticals (SaaS, clean energy, B2B software, PE macro), uses Claude to extract investment-relevant signal, and outputs a structured HTML digest.

**Setup:**
```bash
cd market-intelligence-agent
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key_here
```

**Run:**
```bash
# Full run — all verticals
python market_intelligence_agent.py

# Specific verticals only
python market_intelligence_agent.py --verticals saas cleantech

# Custom output file
python market_intelligence_agent.py --output todays_digest.html
```

**What you get:** An HTML file — open in browser. Shows per-vertical sentiment, signal items (funding/M&A/regulatory/competitive/macro), key themes, and a one-liner summary per vertical.

**Get an Anthropic API key:** console.anthropic.com → API Keys → Create Key (pay-as-you-go, ~$0.01 per run)

---

## How these were built

All three tools were built using an agentic workflow with **Claude Code**:

1. I described what I wanted in plain English — the data model, the output format, the logic
2. Claude Code generated the code scaffolding
3. I iterated on design, edge cases, and output formatting through natural language prompts
4. Final polish and structure done in the repo directly

The workflow is the point: an analyst can now describe a portfolio monitoring problem in plain English and have a working tool within hours — not weeks of waiting for an engineering sprint.

---

## File structure

```
ar-portfolio-tools/
├── dashboard/
│   └── index.html                    # Portfolio KPI dashboard (open in browser)
├── reconciliation-agent/
│   ├── portfolio_reconcile.py        # Main reconciliation script
│   ├── requirements.txt
│   └── sample_data/
│       ├── portfolio_reported.csv    # Example reported figures
│       └── portfolio_model.csv       # Example model/budget figures
├── market-intelligence-agent/
│   ├── market_intelligence_agent.py  # Main agent script
│   └── requirements.txt
└── README.md
```
