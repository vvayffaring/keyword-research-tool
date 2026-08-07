"""
Google Ads Keyword Planner -> CSV Fetcher
==========================================
Calls the Google Ads API's Keyword Plan Idea Service to pull keyword ideas
(search volume, competition, CPC bid ranges) and writes them to a CSV in the
exact format expected by keyword_profitability_parser.py.

SETUP (one-time):
  1. pip install google-ads
  2. You need:
       - A Google Ads "developer token" (from your Google Ads manager account,
         API Center). Basic access is enough for keyword idea data.
       - OAuth2 credentials (client_id, client_secret, refresh_token) OR a
         service account, generated via Google's OAuth2 flow for Ads API.
       - A Google Ads customer ID (10-digit, no dashes) to make calls under.
  3. Create a "google-ads.yaml" file (see Google's docs) OR pass credentials
     via environment variables — this script supports both, see load_client().

     Minimal google-ads.yaml:
       developer_token: "YOUR_DEV_TOKEN"
       client_id: "YOUR_CLIENT_ID"
       client_secret: "YOUR_CLIENT_SECRET"
       refresh_token: "YOUR_REFRESH_TOKEN"
       login_customer_id: "1234567890"   # manager account, if applicable

  Docs: https://developers.google.com/google-ads/api/docs/start

USAGE:
    python fetch_google_ads_keywords.py --seed "running shoes" "hiking boots" \
        --customer-id 1234567890 --output keywords_raw.csv

    Then feed the output into the profitability parser:
    python keyword_profitability_parser.py keywords_raw.csv
"""

import argparse
import csv
import sys
import importlib

def load_client():
    """Loads the Google Ads client from google-ads.yaml in the current
    directory (or GOOGLE_ADS_CONFIGURATION_FILE_PATH env var)."""
    try:
        # Import dynamically to avoid static analysis/import errors when the
        # google-ads package isn't installed in the environment used by the
        # editor or linter.
        GoogleAdsClient = importlib.import_module("google.ads.googleads.client").GoogleAdsClient
    except ImportError:
        sys.exit(
            "Missing dependency. Install it first:\n"
            "    pip install google-ads"
        )
    try:
        # No explicit "version=" here on purpose: pinning an old API version
        # (e.g. v17) will break once Google deprecates it. Omitting it makes
        # the client library use its own current default version.
        return GoogleAdsClient.load_from_storage()
    except Exception as e:
        sys.exit(
            f"Failed to load Google Ads client config: {e}\n\n"
            "Make sure google-ads.yaml exists in this directory (or set "
            "GOOGLE_ADS_CONFIGURATION_FILE_PATH) with your developer_token, "
            "client_id, client_secret, refresh_token, and login_customer_id."
        )


# Common Google Ads geo target constant IDs (expand as needed):
# 2840 = United States, 2826 = United Kingdom, 2036 = Australia, 2124 = Canada
LOCATION_IDS = {"us": "2840", "uk": "2826", "au": "2036", "ca": "2124"}
LANGUAGE_IDS = {"en": "1000", "es": "1003", "fr": "1002", "de": "1001"}


def fetch_keyword_ideas(client, customer_id, seed_keywords, location="us", language="en", page_url=None):
    keyword_plan_idea_service = client.get_service("KeywordPlanIdeaService")
    keyword_competition_level_enum = client.enums.KeywordPlanCompetitionLevelEnum

    request = client.get_type("GenerateKeywordIdeasRequest")
    request.customer_id = customer_id
    request.language = f"languageConstants/{LANGUAGE_IDS.get(language, '1000')}"
    request.geo_target_constants.append(f"geoTargetConstants/{LOCATION_IDS.get(location, '2840')}")
    request.keyword_plan_network = client.enums.KeywordPlanNetworkEnum.GOOGLE_SEARCH

    if page_url and seed_keywords:
        request.keyword_and_url_seed.url = page_url
        request.keyword_and_url_seed.keywords.extend(seed_keywords)
    elif page_url:
        request.url_seed.url = page_url
    else:
        request.keyword_seed.keywords.extend(seed_keywords)

    response = keyword_plan_idea_service.generate_keyword_ideas(request=request)

    rows = []
    for result in response:
        metrics = result.keyword_idea_metrics
        competition_level = keyword_competition_level_enum.Name(metrics.competition) if metrics.competition else "UNKNOWN"
        rows.append({
            "keyword": result.text,
            "search_volume": metrics.avg_monthly_searches or 0,
            "competition": competition_level.title() if competition_level != "UNKNOWN" else "Medium",
            "cpc": round((metrics.low_top_of_page_bid_micros + metrics.high_top_of_page_bid_micros) / 2 / 1_000_000, 2)
            if metrics.low_top_of_page_bid_micros else "",
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description="Fetch keyword ideas from Google Ads API and save as CSV.")
    parser.add_argument("--seed", nargs="+", required=False, default=[], help="Seed keyword(s), e.g. --seed \"running shoes\" \"hiking boots\"")
    parser.add_argument("--page-url", help="Optional page URL to derive keyword ideas from (used with or instead of --seed)")
    parser.add_argument("--customer-id", required=True, help="Google Ads customer ID, 10 digits, no dashes")
    parser.add_argument("--location", default="us", choices=list(LOCATION_IDS.keys()), help="Target location (default: us)")
    parser.add_argument("--language", default="en", choices=list(LANGUAGE_IDS.keys()), help="Target language (default: en)")
    parser.add_argument("--output", default="keywords_raw.csv", help="Output CSV filename")
    args = parser.parse_args()

    if not args.seed and not args.page_url:
        sys.exit("Provide at least one of --seed or --page-url.")

    client = load_client()
    rows = fetch_keyword_ideas(
        client,
        customer_id=args.customer_id.replace("-", ""),
        seed_keywords=args.seed,
        location=args.location,
        language=args.language,
        page_url=args.page_url,
    )

    if not rows:
        print("No keyword ideas returned.")
        return

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["keyword", "search_volume", "competition", "cpc"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} keyword ideas to {args.output}")
    print(f"Next: python keyword_profitability_parser.py {args.output}")


if __name__ == "__main__":
    main()
