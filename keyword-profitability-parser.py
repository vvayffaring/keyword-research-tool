"""
Keyword Profitability Parser
=============================
Reads a CSV of keyword data and scores each keyword by an SEO "opportunity"
formula: high search volume + low competition = more profitable/attainable.

USAGE:
    python keyword_profitability_parser.py input.csv
    python keyword_profitability_parser.py input.csv --top 25 --min-volume 100

INPUT CSV REQUIREMENTS:
    Needs at least these columns (case-insensitive, flexible naming):
      - keyword          (e.g. "keyword", "term", "query")
      - search volume     (e.g. "search_volume", "volume", "avg_monthly_searches")
      - competition        (e.g. "competition", "difficulty", "kd")
                           accepts either a 0-1 / 0-100 numeric score,
                           or text values: Low / Medium / High

    Optional:
      - cpc                (used only to display alongside results)

If your export uses different headers, edit COLUMN_ALIASES below.

OUTPUT:
    Prints top N profitable keywords to console and writes
    "profitable_keywords_output.csv" sorted by opportunity score.
"""

import argparse
import csv
import sys
from pathlib import Path

# Map your CSV's actual column names to these normalized fields if needed.
COLUMN_ALIASES = {
    "keyword": ["keyword", "term", "query", "keywords"],
    "volume": ["search_volume", "volume", "avg_monthly_searches", "monthly_searches", "search volume"],
    "competition": ["competition", "difficulty", "kd", "keyword_difficulty", "comp"],
    "cpc": ["cpc", "cost_per_click", "avg_cpc"],
}

TEXT_COMPETITION_MAP = {"low": 0.15, "medium": 0.5, "high": 0.85}


def find_column(headers, aliases):
    lower_headers = {h.lower().strip(): h for h in headers}
    for alias in aliases:
        if alias in lower_headers:
            return lower_headers[alias]
    return None


def normalize_competition(raw):
    if raw is None or raw == "":
        return None
    raw = str(raw).strip().lower()
    if raw in TEXT_COMPETITION_MAP:
        return TEXT_COMPETITION_MAP[raw]
    try:
        val = float(raw)
        # If it looks like a 0-100 scale, rescale to 0-1
        return val / 100 if val > 1 else val
    except ValueError:
        return None


def load_keywords(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []

        col_kw = find_column(headers, COLUMN_ALIASES["keyword"])
        col_vol = find_column(headers, COLUMN_ALIASES["volume"])
        col_comp = find_column(headers, COLUMN_ALIASES["competition"])
        col_cpc = find_column(headers, COLUMN_ALIASES["cpc"])

        missing = [name for name, col in [("keyword", col_kw), ("volume", col_vol), ("competition", col_comp)] if not col]
        if missing:
            sys.exit(
                f"Error: could not find column(s) for {missing} in {path}.\n"
                f"Detected headers: {headers}\n"
                f"Edit COLUMN_ALIASES in the script to match your file."
            )

        rows = []
        for r in reader:
            keyword = (r.get(col_kw) or "").strip()
            if not keyword:
                continue
            try:
                volume = float(r.get(col_vol) or 0)
            except ValueError:
                volume = 0
            competition = normalize_competition(r.get(col_comp))
            if competition is None:
                continue
            cpc = r.get(col_cpc) if col_cpc else None

            rows.append({"keyword": keyword, "volume": volume, "competition": competition, "cpc": cpc})
        return rows


def score_keywords(rows):
    for r in rows:
        # Opportunity score: reward volume, penalize competition.
        # (1 - competition) keeps low-competition keywords near full weight.
        r["opportunity_score"] = round(r["volume"] * (1 - r["competition"]), 2)
    return sorted(rows, key=lambda r: r["opportunity_score"], reverse=True)


def main():
    parser = argparse.ArgumentParser(description="Score keywords by volume vs. competition.")
    parser.add_argument("input_csv", help="Path to input CSV with keyword data")
    parser.add_argument("--top", type=int, default=20, help="Number of top keywords to display (default 20)")
    parser.add_argument("--min-volume", type=float, default=0, help="Filter out keywords below this search volume")
    parser.add_argument("--max-competition", type=float, default=1.0, help="Filter out keywords above this competition (0-1 scale)")
    parser.add_argument("--output", default="profitable_keywords_output.csv", help="Output CSV filename")
    args = parser.parse_args()

    if not Path(args.input_csv).exists():
        sys.exit(f"File not found: {args.input_csv}")

    rows = load_keywords(args.input_csv)
    rows = [r for r in rows if r["volume"] >= args.min_volume and r["competition"] <= args.max_competition]
    ranked = score_keywords(rows)

    if not ranked:
        print("No keywords matched your filters.")
        return

    print(f"\nTop {min(args.top, len(ranked))} profitable keywords (by opportunity score):\n")
    print(f"{'Keyword':<40}{'Volume':>10}{'Competition':>13}{'CPC':>10}{'Score':>12}")
    print("-" * 87)
    for r in ranked[: args.top]:
        cpc_display = r["cpc"] if r["cpc"] else "-"
        print(f"{r['keyword'][:38]:<40}{r['volume']:>10.0f}{r['competition']:>13.2f}{str(cpc_display):>10}{r['opportunity_score']:>12.2f}")

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["keyword", "volume", "competition", "cpc", "opportunity_score"])
        writer.writeheader()
        writer.writerows(ranked)

    print(f"\nFull ranked list ({len(ranked)} keywords) saved to: {args.output}")


if __name__ == "__main__":
    main()
