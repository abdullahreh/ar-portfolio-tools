# Market Intelligence Agent

An autonomous agent that monitors news across PE-relevant verticals, uses Claude to extract investment-grade signal, and structures findings into a daily HTML digest.

## The problem it solves

Deal teams spend hours each week trawling through news to stay current on sectors relevant to their portfolio and pipeline. This agent compresses that into a 30-second read — automatically fetching, filtering, and structuring the signal that actually matters for investment decision-making.

## What it covers

| Vertical | What it monitors |
|----------|-----------------|
| SaaS & Cloud Infrastructure | Funding rounds, M&A, IPOs, competitive moves in cloud security and B2B software |
| Clean Energy & Deeptech | Carbon capture, synthetic fuels, energy transition investment |
| B2B Software & Edtech | e-Learning, HR tech, workforce software deals |
| PE Market & Macro | Fund activity, M&A market conditions, rate environment |

## Setup

**Step 1 — Python**
```bash
python --version   # need 3.8+
```

**Step 2 — Install dependencies**
```bash
pip install -r requirements.txt
```

**Step 3 — Get an Anthropic API key**
Go to console.anthropic.com → API Keys → Create Key. Costs ~$0.01 per run on Claude Opus.

**Step 4 — Set your key**
```bash
# Mac/Linux
export ANTHROPIC_API_KEY=sk-ant-your-key-here

# Windows
set ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Or open `market_intelligence_agent.py` and paste your key on line ~40:
```python
ANTHROPIC_API_KEY = "sk-ant-your-key-here"
```
(Don't commit this to GitHub — add `.env` to your `.gitignore`)

## How to run

```bash
# Run all verticals (default)
python market_intelligence_agent.py

# Specific verticals
python market_intelligence_agent.py --verticals saas cleantech

# Custom output filename
python market_intelligence_agent.py --output monday_digest.html
```

Available vertical keys: `saas`, `cleantech`, `edtech`, `pe_macro`

## What the output looks like

**Terminal:**
```
══════════════════════════════════════════════════════════
  AR CAPITAL · MARKET INTELLIGENCE AGENT
  07 Apr 2026
══════════════════════════════════════════════════════════

  ▶  SaaS & Cloud Infrastructure
     fetching: SaaS funding round 2025...
     16 items retrieved → analysing with Claude...
     sentiment: positive
     signals:   3

  ▶  Clean Energy & Deeptech
     ...

  ✓ Digest saved → market_digest.html
```

**HTML digest:** A dark-themed, Bloomberg-style report showing:
- Per-vertical sentiment (positive / neutral / cautious)
- Signal items tagged by type (funding / M&A / regulatory / competitive / macro)
- Key themes with investment implications
- One-liner summary per vertical

## How to automate it (optional)

To run every morning automatically:

**Mac (cron):**
```bash
crontab -e
# Add this line to run at 7:30am every weekday:
30 7 * * 1-5 cd /path/to/market-intelligence-agent && python market_intelligence_agent.py
```

**Windows (Task Scheduler):**
Create a basic task → Daily → run `python market_intelligence_agent.py`

## How this was built

Described the requirements to Claude Code in plain English:
- *"Fetch news across these PE verticals, filter for investment-relevant signal, have Claude categorise each item by type, output as a clean HTML digest"*

Claude Code generated the fetch/analyse/render scaffold. I iterated on the vertical configuration, signal taxonomy (funding/M&A/regulatory/competitive/macro), and HTML design. The whole thing took an afternoon.
