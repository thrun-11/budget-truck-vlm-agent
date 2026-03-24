# Budget Truck VLM Agent

A **VLM (Vision-Language Model) browser agent** that navigates [budgettruck.com](https://www.budgettruck.com/) using AI vision, fills the search form, and returns structured truck listing data — **without any hardcoded CSS selectors or XPaths**.

## Architecture

```
User Form → FastAPI → LangGraph Workflow → browser-use Agent (Gemini/GPT-4o) → Pydantic Validation → JSON Response

┌────────────────────────────────────────────────────────────────────────┐
│                          LangGraph StateGraph                          │
│                                                                        │
│  START → run_browser_agent ──→ validate_and_format → END               │
│                │         ↑                                             │
│                │ error   │ retry (up to 2×)                            │
│                └──→ increment_retry                                    │
└────────────────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer               | Technology                         |
|---------------------|------------------------------------|
| Backend             | **FastAPI** (Python)               |
| Data Validation     | **Pydantic v2**                    |
| Agent Orchestration | **LangGraph**                      |
| Browser Automation  | **browser-use** + Playwright       |
| AI Vision Model     | **Gemini 2.5 Flash** or **GPT-4o** |
| Package Manager     | **uv**                             |

## Prerequisites

- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/)** (recommended package manager)
- **API Key**: Either:
  - **Google Gemini API key** (recommended — free tier available) — get at https://aistudio.google.com/apikey
  - **OpenAI API key** with GPT-4o access — get at https://platform.openai.com/api-keys

## Setup

```bash
# 1. Clone the repo
git clone <repo-url>
cd budgetTruck

# 2. Install dependencies
uv sync

# 3. Install Playwright's Chromium browser
uv run playwright install chromium

# 4. Configure API key
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY (recommended) or OPENAI_API_KEY
```

## Running

```bash
# Start the server
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

## Usage

1. Fill in the form fields:
   - **Pick Up Location** — city, state or zip code
   - **Return to same location** — Yes / No
   - **Drop Off Location** — (appears if one-way)
   - **Pickup Date** — select a date
   - **Pickup Time** — select from dropdown
   - **Email** — your email address
2. Click **"Get Rates"**
3. Wait 30–60 seconds while the VLM agent navigates Budget Truck's website
4. View the structured truck listings

## Output Format

```json
{
  "listings": [
    {
      "provider_name": "Budget",
      "vehicle_class": "12' Truck",
      "total_price": 29.95,
      "currency": "USD",
      "availability": true,
      "vendor_data": {
        "clearance": "8ft. 9in.",
        "interior_length": "12ft. 6in.",
        "interior_width": "6ft. 4in.",
        "interior_height": "6ft. 2in.",
        "has_ez_load_ramp": true,
        "additional_specs": {}
      }
    }
  ],
  "errors": []
}
```

## Key Design Decisions

- **Zero selectors**: The agent uses natural-language instructions to visually locate and interact with form elements — no CSS selectors or XPaths
- **Self-healing**: LangGraph retries the browser agent up to 2× on failure
- **Per-record validation**: Invalid listings are individually skipped (not crashing) with reasons tracked in the `errors` array
- **Catch-all specs**: `vendor_data.additional_specs` captures any visible detail not covered by the explicit fields

## Project Structure

```
budgetTruck/
├── pyproject.toml      # Dependencies (uv)
├── .env                # API keys (not committed)
├── .env.example        # Template
├── main.py             # FastAPI entrypoint
├── schemas.py          # Pydantic v2 models
├── agent.py            # browser-use agent + LLM prompt
├── graph.py            # LangGraph StateGraph
├── static/
│   └── index.html      # Input form
└── README.md
```

## Requirements Verification

This project meets all requirements from the [vlm-agent.md](vlm-agent.md) specification:

| Requirement | Status | Implementation |
|-------------|--------|----------------|
| **Input Form** | ✅ | `static/index.html` with all 6 fields: Pick Up Location, Return to Same Location (Yes/No radio), Drop Off Location, Pickup Date, Pickup Time, Email |
| **Submit Button** | ✅ | "Get Rates" button triggers backend agent |
| **Headless Browser** | ✅ | Playwright Chromium via browser-use (`headless=True`) |
| **Zero Hardcoded Selectors** | ✅ | Agent uses only natural-language visual instructions — no CSS/XPath anywhere |
| **Visual Form Filling** | ✅ | VLM identifies fields by sight using Gemini 2.5 Flash or GPT-4o vision |
| **Submit Search** | ✅ | Agent clicks "Find Your Truck" button |
| **Results Extraction** | ✅ | All truck listings scraped from results page |
| **Structured JSON Output** | ✅ | JSON array with required fields: `provider_name`, `vehicle_class`, `total_price`, `currency` |
| **vendor_data Object** | ✅ | Contains `clearance`, `interior_length`, `interior_width`, `interior_height`, `has_ez_load_ramp`, `additional_specs` |
| **Invalid Records Handling** | ✅ | Skipped per-record with reasons logged in `errors` array — no crashes |
| **FastAPI Backend** | ✅ | `main.py` serves form at `/`, API at `POST /api/search` |
| **Pydantic v2 Validation** | ✅ | `schemas.py` defines `SearchInput`, `TruckListing`, `TruckVendorData`, `TruckListingsResult` |
| **LangGraph Orchestration** | ✅ | `graph.py` defines 3-node StateGraph with conditional retry edges |
| **Browser-Use Library** | ✅ | Used for VLM-powered browser automation |
| **Self-Healing / Retry Logic** | ✅ | Up to 2 automatic retries on browser agent failure |
| **Error Handling** | ✅ | Clear error messages returned on failure — system never crashes |
| **Clean Code Structure** | ✅ | 4-file separation: schemas → agent → graph → main |

## Test Results

**Latest test (2026-03-25)**: SUCCESS

- **Runtime**: ~2 minutes
- **Listings extracted**: 4 trucks (Cargo Van, 12', 16', 26' Moving Truck)
- **Validation**: All 4 listings passed Pydantic validation, 0 skipped
- **Return location logic**: Correctly selected "No" for same-location return
- **Availability detection**: All trucks correctly marked as available

### Capabilities Verified

| Capability | Status |
|------------|--------|
| Visual navigation | ✅ |
| Cookie banner handling | ✅ |
| Form filling | ✅ |
| Date picker handling | ✅ |
| Results extraction | ✅ |
| JSON output | ✅ |
| Catch-all specs | ✅ |

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `No API key configured` | Add `GOOGLE_API_KEY` or `OPENAI_API_KEY` to `.env` (Gemini is recommended) |
| `playwright._impl._errors.Error` | Run `uv run playwright install chromium` |
| Agent times out | Increase `max_steps` in `agent.py` (default: 50) |
| No listings returned | Check Budget Truck site is accessible; try a known valid location like "New York, NY" |
| API quota exceeded | If using OpenAI, add credits; or switch to Gemini by setting `GOOGLE_API_KEY` |
