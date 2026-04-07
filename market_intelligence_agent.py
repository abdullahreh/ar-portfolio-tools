"""
market_intelligence_agent.py
─────────────────────────────────────────────────────────────────────────────
Autonomous market intelligence agent for PE portfolio monitoring.

WHAT IT DOES:
  1. Fetches recent news across PE-relevant verticals using web search
  2. Uses Claude to extract signal from noise — filtering for investment-
     relevant developments (funding rounds, M&A, regulatory shifts,
     technology disruption, earnings flags)
  3. Structures findings by vertical and importance
  4. Outputs a clean HTML digest you can open in any browser

HOW TO RUN:
  python market_intelligence_agent.py
  python market_intelligence_agent.py --verticals saas cleantech
  python market_intelligence_agent.py --output my_digest.html

SETUP:
  pip install -r requirements.txt
  export ANTHROPIC_API_KEY=your_key_here   (Mac/Linux)
  set ANTHROPIC_API_KEY=your_key_here      (Windows)

  Or paste your key directly into the ANTHROPIC_API_KEY variable below
  (line ~40) — just don't commit it to GitHub.

BUILT WITH: Claude Code
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime
from pathlib import Path

# ── CONFIGURATION ─────────────────────────────────────────────────────────────

# Paste your Anthropic API key here if you don't want to use env vars
# Leave as None to read from ANTHROPIC_API_KEY environment variable
ANTHROPIC_API_KEY = None

MODEL = "claude-opus-4-6"

VERTICALS = {
    "saas": {
        "label": "SaaS & Cloud Infrastructure",
        "queries": [
            "SaaS funding round 2025",
            "cloud security M&A deal",
            "B2B software acquisition",
            "enterprise software IPO",
        ],
        "color": "#0099ff",
    },
    "cleantech": {
        "label": "Clean Energy & Deeptech",
        "queries": [
            "synthetic fuel startup funding",
            "carbon capture investment 2025",
            "clean energy deeptech round",
            "direct air capture commercialisation",
        ],
        "color": "#00e5a0",
    },
    "edtech": {
        "label": "B2B Software & Edtech",
        "queries": [
            "edtech B2B SaaS funding 2025",
            "e-learning platform acquisition",
            "workforce technology deal",
            "HR tech private equity",
        ],
        "color": "#a78bfa",
    },
    "pe_macro": {
        "label": "PE Market & Macro",
        "queries": [
            "private equity deal activity 2025",
            "PE fund raising news",
            "M&A market outlook",
            "interest rates private equity impact",
        ],
        "color": "#ffaa00",
    },
}

# ── NEWS FETCHER ──────────────────────────────────────────────────────────────

def fetch_news(query: str, max_results: int = 5) -> list[dict]:
    """
    Fetch news headlines using the DuckDuckGo Instant Answer API.
    No API key required — works out of the box.
    Falls back to mock data if network is unavailable.
    """
    try:
        encoded_query = urllib.parse.quote(query)
        url = f"https://api.duckduckgo.com/?q={encoded_query}&format=json&no_redirect=1&no_html=1"
        
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode())
        
        results = []
        
        # Pull from RelatedTopics
        for topic in data.get("RelatedTopics", [])[:max_results]:
            if isinstance(topic, dict) and topic.get("Text"):
                results.append({
                    "title": topic["Text"][:120],
                    "url": topic.get("FirstURL", ""),
                    "source": "DuckDuckGo",
                })
        
        # If sparse, add Abstract
        if data.get("AbstractText") and len(results) < 2:
            results.insert(0, {
                "title": data["AbstractText"][:120],
                "url": data.get("AbstractURL", ""),
                "source": data.get("AbstractSource", "Web"),
            })
        
        return results[:max_results]

    except Exception:
        # Return placeholder so the agent still runs without network
        return [
            {
                "title": f"[Network unavailable — sample result for: {query}]",
                "url": "",
                "source": "Offline",
            }
        ]


# ── CLAUDE ANALYSER ───────────────────────────────────────────────────────────

def analyse_with_claude(vertical_label: str, raw_items: list[dict], api_key: str) -> dict:
    """
    Send raw news items to Claude. Returns structured analysis:
    - key_themes: list of 2-3 sentence observations
    - signal_items: list of {headline, why_it_matters, signal_type}
    - overall_sentiment: 'positive' | 'neutral' | 'cautious'
    - one_liner: single sentence summary for the digest header
    """

    if not raw_items:
        return {
            "key_themes": ["No data retrieved for this vertical."],
            "signal_items": [],
            "overall_sentiment": "neutral",
            "one_liner": "Insufficient data.",
        }

    items_text = "\n".join(
        f"- {item['title']} [source: {item['source']}]" for item in raw_items
    )

    prompt = f"""You are a senior analyst at a private equity firm preparing a daily market intelligence digest.

Vertical: {vertical_label}

Raw news items retrieved:
{items_text}

Your task:
1. Extract only the investment-relevant signal — ignore noise, PR fluff, or generic market commentary
2. Focus on: funding rounds, M&A activity, regulatory shifts, technology disruption, competitive dynamics, earnings surprises

Respond ONLY with a JSON object in this exact format (no markdown, no preamble):
{{
  "one_liner": "One crisp sentence summarising the most important development in this vertical today",
  "overall_sentiment": "positive" or "neutral" or "cautious",
  "key_themes": ["Theme 1 in 1-2 sentences", "Theme 2 in 1-2 sentences"],
  "signal_items": [
    {{
      "headline": "Short headline",
      "why_it_matters": "1-2 sentences on investment implications",
      "signal_type": "funding" or "ma" or "regulatory" or "competitive" or "macro"
    }}
  ]
}}

Be specific and analytical. If the data is thin, say so honestly rather than padding."""

    try:
        import json as _json
        
        payload = _json.dumps({
            "model": MODEL,
            "max_tokens": 800,
            "messages": [{"role": "user", "content": prompt}],
        }).encode()

        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
            },
        )

        with urllib.request.urlopen(req, timeout=30) as resp:
            result = _json.loads(resp.read().decode())
            text = result["content"][0]["text"].strip()
            # Strip any accidental markdown fences
            text = text.replace("```json", "").replace("```", "").strip()
            return _json.loads(text)

    except Exception as e:
        return {
            "one_liner": f"Analysis unavailable ({type(e).__name__}). Add your ANTHROPIC_API_KEY to enable AI synthesis.",
            "overall_sentiment": "neutral",
            "key_themes": [item["title"] for item in raw_items[:3]],
            "signal_items": [],
        }


# ── HTML RENDERER ─────────────────────────────────────────────────────────────

def render_html(results: dict, date_str: str) -> str:
    sentiment_colors = {
        "positive": "#00e5a0",
        "cautious": "#ff6b35",
        "neutral": "#6b7591",
    }

    signal_labels = {
        "funding": ("💰", "#00e5a0", "#0d2b22"),
        "ma": ("🤝", "#0099ff", "#0a1e30"),
        "regulatory": ("⚖️", "#ffaa00", "#2b2200"),
        "competitive": ("⚡", "#a78bfa", "#1a1230"),
        "macro": ("📊", "#6b7591", "#1a1c22"),
    }

    vertical_sections = ""
    for v_key, v_data in results.items():
        analysis = v_data["analysis"]
        color = v_data["color"]
        label = v_data["label"]
        sentiment = analysis.get("overall_sentiment", "neutral")
        sent_color = sentiment_colors.get(sentiment, "#6b7591")

        signal_cards = ""
        for item in analysis.get("signal_items", []):
            sig_type = item.get("signal_type", "macro")
            icon, badge_color, badge_bg = signal_labels.get(sig_type, ("📌", "#6b7591", "#1a1c22"))
            signal_cards += f"""
            <div class="signal-card">
              <div class="signal-badge" style="background:{badge_bg};color:{badge_color};border-color:{badge_color}">
                {icon} {sig_type.upper()}
              </div>
              <div class="signal-headline">{item.get('headline','')}</div>
              <div class="signal-why">{item.get('why_it_matters','')}</div>
            </div>"""

        themes_html = "".join(
            f"<li>{t}</li>" for t in analysis.get("key_themes", [])
        )

        vertical_sections += f"""
      <div class="vertical-panel">
        <div class="vertical-header" style="border-left:3px solid {color}">
          <div class="vertical-label" style="color:{color}">{label}</div>
          <div class="sentiment-tag" style="color:{sent_color};border-color:{sent_color}">
            {sentiment.upper()}
          </div>
        </div>
        <div class="one-liner">{analysis.get('one_liner','')}</div>
        {"<div class='signal-cards'>" + signal_cards + "</div>" if signal_cards else ""}
        <ul class="themes">{themes_html}</ul>
      </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>Market Intelligence Digest · {date_str}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@300;400;500&display=swap" rel="stylesheet"/>
  <style>
    :root {{
      --bg:#0a0c10;--bg2:#11141b;--bg3:#181c26;
      --border:#1e2433;--accent:#00e5a0;
      --text:#e8edf5;--muted:#6b7591;--muted2:#8892aa;
      --mono:'IBM Plex Mono',monospace;--sans:'IBM Plex Sans',sans-serif;
    }}
    *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
    body{{font-family:var(--sans);background:var(--bg);color:var(--text);min-height:100vh;padding:0 0 64px}}
    header{{background:rgba(10,12,16,.95);border-bottom:1px solid var(--border);padding:0 32px;height:56px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:10}}
    .logo{{font-family:var(--mono);font-size:12px;font-weight:600;letter-spacing:.08em;display:flex;align-items:center;gap:10px}}
    .logo-mark{{width:26px;height:26px;border:1.5px solid var(--accent);display:grid;place-items:center;font-size:10px;color:var(--accent)}}
    .header-date{{font-family:var(--mono);font-size:10px;color:var(--muted)}}
    main{{max-width:900px;margin:0 auto;padding:40px 32px}}
    h1{{font-size:22px;font-weight:300;letter-spacing:-.02em;margin-bottom:4px}}
    h1 span{{color:var(--accent);font-weight:500}}
    .subtitle{{font-family:var(--mono);font-size:10px;color:var(--muted);margin-bottom:40px;letter-spacing:.06em;text-transform:uppercase}}
    .vertical-panel{{background:var(--bg2);border:1px solid var(--border);padding:24px;margin-bottom:16px}}
    .vertical-header{{display:flex;align-items:center;justify-content:space-between;padding-left:12px;margin-bottom:12px}}
    .vertical-label{{font-family:var(--mono);font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase}}
    .sentiment-tag{{font-family:var(--mono);font-size:9px;border:1px solid;padding:2px 8px;letter-spacing:.1em}}
    .one-liner{{font-size:14px;color:var(--text);margin-bottom:16px;font-weight:300;line-height:1.5;padding-left:12px;border-left:none}}
    .signal-cards{{display:flex;flex-direction:column;gap:10px;margin-bottom:16px}}
    .signal-card{{background:var(--bg3);border:1px solid var(--border);padding:14px 16px}}
    .signal-badge{{font-family:var(--mono);font-size:9px;border:1px solid;padding:1px 6px;display:inline-block;margin-bottom:6px;letter-spacing:.08em}}
    .signal-headline{{font-size:13px;font-weight:500;margin-bottom:4px;color:var(--text)}}
    .signal-why{{font-size:12px;color:var(--muted2);line-height:1.5}}
    .themes{{padding-left:28px;margin-top:4px}}
    .themes li{{font-size:12px;color:var(--muted2);line-height:1.6;margin-bottom:4px}}
    footer{{border-top:1px solid var(--border);padding:16px 32px;font-family:var(--mono);font-size:9px;color:var(--muted);display:flex;justify-content:space-between}}
  </style>
</head>
<body>
<header>
  <div class="logo"><div class="logo-mark">AR</div>MARKET INTELLIGENCE · AR CAPITAL</div>
  <div class="header-date">{date_str}</div>
</header>
<main>
  <h1>Daily <span>Market Digest</span></h1>
  <div class="subtitle">PE Portfolio Verticals · AI-Synthesised · {date_str}</div>
  {vertical_sections}
</main>
<footer>
  <span>AR CAPITAL · MARKET INTELLIGENCE AGENT · BUILT WITH CLAUDE CODE</span>
  <span>Generated {datetime.now().strftime("%d %b %Y %H:%M")}</span>
</footer>
</body>
</html>"""


# ── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Autonomous market intelligence agent for PE portfolio monitoring"
    )
    parser.add_argument(
        "--verticals",
        nargs="+",
        choices=list(VERTICALS.keys()),
        default=list(VERTICALS.keys()),
        help="Which verticals to cover (default: all)",
    )
    parser.add_argument(
        "--output",
        default="market_digest.html",
        help="Output HTML file (default: market_digest.html)",
    )
    args = parser.parse_args()

    # ── Get API key ──
    api_key = ANTHROPIC_API_KEY or os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        print("\n  ⚠  No ANTHROPIC_API_KEY found.")
        print("     The agent will still run and fetch news,")
        print("     but AI synthesis will be skipped.")
        print("     Set your key: export ANTHROPIC_API_KEY=sk-ant-...\n")

    date_str = datetime.now().strftime("%d %b %Y")
    print(f"\n{'═'*58}")
    print(f"  AR CAPITAL · MARKET INTELLIGENCE AGENT")
    print(f"  {date_str}")
    print(f"{'═'*58}\n")

    results = {}
    for v_key in args.verticals:
        v_config = VERTICALS[v_key]
        print(f"  ▶  {v_config['label']}")

        # Fetch news across all queries for this vertical
        all_items = []
        for query in v_config["queries"]:
            print(f"     fetching: {query}...")
            items = fetch_news(query, max_results=4)
            all_items.extend(items)

        # Deduplicate by title
        seen = set()
        unique_items = []
        for item in all_items:
            if item["title"] not in seen:
                seen.add(item["title"])
                unique_items.append(item)

        print(f"     {len(unique_items)} items retrieved → analysing with Claude...")
        analysis = analyse_with_claude(v_config["label"], unique_items[:12], api_key)
        
        print(f"     sentiment: {analysis.get('overall_sentiment','—')}")
        print(f"     signals:   {len(analysis.get('signal_items',[]))}\n")

        results[v_key] = {
            "label": v_config["label"],
            "color": v_config["color"],
            "analysis": analysis,
        }

    # Render HTML
    html = render_html(results, date_str)
    output_path = Path(args.output)
    output_path.write_text(html, encoding="utf-8")

    print(f"{'═'*58}")
    print(f"  ✓ Digest saved → {output_path.resolve()}")
    print(f"    Open in your browser to view.")
    print(f"{'═'*58}\n")


if __name__ == "__main__":
    main()
