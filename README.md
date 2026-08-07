# Keyword Research Tool

A small, personal Python tool for SEO keyword research. It retrieves keyword
planning data from the Google Ads API and ranks candidate keywords by an
"opportunity" score that favors high search volume and low competition.

This is a personal/non-commercial project — not a product or service offered
to any external users or clients. It's used solely by the developer for
internal content and SEO planning.

## What it does

1. **Fetch keyword ideas** — calls the Google Ads API's Keyword Plan Idea
   Service (`GenerateKeywordIdeas`) to pull search volume, competition level,
   and CPC estimates for a list of seed keywords or a target URL.
2. **Score for opportunity** — a separate script reads the resulting data and
   ranks keywords using:

   ```
   opportunity_score = search_volume × (1 − competition)
   ```

   High-volume, low-competition keywords score highest, surfacing the best
   content opportunities first.
3. **Export results** — outputs a ranked CSV for use in content planning.

## Tech stack

- Python 3
- [`google-ads`](https://github.com/googleads/google-ads-python) — official
  Google Ads API client library
- Standard library (`csv`, `argparse`) for data handling and CLI

## Scope

- Read-only use of the Keyword Plan Idea Service only.
- No campaign, ad group, or account creation/management.
- No conversion tracking, remarketing, or reporting APIs.
- No third-party or external users — single-developer, internal use only.

## Status

Personal project, actively used for my own SEO/content research.
