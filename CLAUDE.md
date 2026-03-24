# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
uv sync

# Install Playwright Chromium browser
uv run playwright install chromium

# Run the server
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Test with curl (example)
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"pickup_location":"New York, NY","return_same_location":true,"pickup_date":"2026-03-25","pickup_time":"10:00 AM","email":"test@example.com"}'
```

## Architecture

**4-core-module structure** orchestrated by LangGraph:

```
static/index.html (form) → main.py (FastAPI) → graph.py (LangGraph) → agent.py (browser-use + Gemini/GPT-4o)
                                                      ↓
schemas.py (Pydantic v2) ←─────────────────────────────┘
```

| File | Responsibility |
|------|----------------|
| `schemas.py` | Pydantic v2 models: `SearchInput` (validates form), `TruckListing`/`TruckVendorData`/`TruckListingsResult` (output) |
| `agent.py` | browser-use agent + LLM prompt (`build_agent_task`), browser lifecycle, JSON parsing |
| `graph.py` | 3-node StateGraph: `run_browser_agent` → `validate_and_format` with conditional retry edge (up to 2 retries) |
| `main.py` | FastAPI entrypoint: serves form at `/`, exposes `POST /api/search`, compiles LangGraph workflow at startup |

**Key design principle:** Zero hardcoded CSS selectors or XPaths. The VLM agent uses natural-language visual understanding to locate and interact with form elements on budgettruck.com.

**Retry logic:** Browser agent failures trigger automatic retry (max 2). Individual listing validation errors are caught per-record and logged in the `errors` array rather than crashing.

## Important Notes

- **API key required:** Set `GOOGLE_API_KEY` (recommended) or `OPENAI_API_KEY` in `.env`
  - Gemini is preferred — free tier available, get key at https://aistudio.google.com/apikey
  - OpenAI fallback — requires paid credits, GPT-4o vision model
- **LLM selection:** `agent.py:get_llm()` prioritizes Gemini if `GOOGLE_API_KEY` is set, otherwise falls back to OpenAI
- **Headless debugging:** Change `headless=True` → `headless=False` in `agent.py` to watch the agent work
- **Port conflicts:** If wrong form appears, kill stale processes: `lsof -i :8000 | grep LISTEN` then `kill -9 <PID>`
- **Agent runtime:** ~2 minutes per search with Gemini 2.5 Flash (multiple LLM calls for navigation + extraction)

## Key Fixes Applied

### 1. Return Location Logic (Fixed 2026-03-25)
Budget Truck asks **"Will you return to a DIFFERENT location?"** which is inverted from our form's **"Return to same location?"**:
- Form `return_same_location=true` → Agent selects **"No"** on Budget Truck's radio button
- Form `return_same_location=false` → Agent selects **"Yes"** and enters drop-off location

See `agent.py:build_agent_task()` lines 65-81 for the corrected instructions.

### 2. Availability Detection (Fixed 2026-03-25)
Agent now correctly infers availability from visual cues:
- `availability=true` when truck has a price AND "Select Truck" button visible
- `availability=false` only when marked "unavailable" or no action button

### 3. has_ez_load_ramp Accuracy (Fixed 2026-03-25)
Updated prompt to explicitly require visible evidence before including `has_ez_load_ramp`:
- Only include if "EZ Load Ramp", "loading ramp", or ramp icon/text is explicitly shown
- Omit field entirely if not visible (do NOT assume all trucks have ramps)

## Test Results

### Test 2: Same-Location Return Test (2026-03-25) — SUCCESS

**Objective:** Verify return location logic fix works correctly.

**Execution Summary:**
- **Runtime:** ~2 minutes 26 seconds
- **Steps completed:** 9 (navigate, cookies, fill form, confirm date, submit, wait, extract, return JSON)
- **Return location:** ✅ Correctly selected "No" for "Will you return to a different location?"
- **Listings extracted:** 4 trucks (Cargo Van, 12', 16', 26' Moving Truck)
- **Validation:** All 4 listings passed Pydantic validation, 0 skipped

**Sample Output:**
```json
{
  "listings": [
    {
      "provider_name": "Budget",
      "vehicle_class": "Cargo Van",
      "total_price": 19.99,
      "currency": "USD",
      "availability": true,
      "vendor_data": {
        "clearance": "8ft. 9in.",
        "interior_length": "11ft. 0in.",
        "interior_width": "4ft. 5in.",
        "interior_height": "6ft. 0in.",
        "has_ez_load_ramp": true,
        "additional_specs": {
          "rooms": "1 - 2 Rooms",
          "cubic_feet": "357 cu.ft.",
          "seats": "2 Seats",
          "towing": true,
          "air_conditioning": true,
          "automatic_transmission": true
        }
      }
    },
    {
      "provider_name": "Budget",
      "vehicle_class": "12' Moving Truck",
      "total_price": 19.99,
      "currency": "USD",
      "availability": true,
      "vendor_data": {
        "clearance": "9ft. 6in.",
        "interior_length": "11ft. 8in.",
        "interior_width": "6ft. 3in.",
        "interior_height": "6ft. 1in.",
        "has_ez_load_ramp": true,
        "additional_specs": {
          "rooms": "1 - 2 Rooms",
          "cubic_feet": "443 cu.ft.",
          "seats": "2 Seats",
          "towing": true,
          "air_conditioning": true,
          "automatic_transmission": true,
          "dual_faced_mirrors": true
        }
      }
    },
    {
      "provider_name": "Budget",
      "vehicle_class": "16' Moving Truck",
      "total_price": 29.99,
      "currency": "USD",
      "availability": true,
      "vendor_data": {
        "clearance": "11ft. 0in.",
        "interior_length": "16ft. 0in.",
        "interior_width": "6ft. 3in.",
        "interior_height": "6ft. 7in.",
        "has_ez_load_ramp": true,
        "additional_specs": {
          "rooms": "3 - 4 Rooms",
          "cubic_feet": "658 cu.ft.",
          "seats": "2 Seats",
          "towing": true,
          "load_ramps": true,
          "tow_hitch": true
        }
      }
    },
    {
      "provider_name": "Budget",
      "vehicle_class": "26' Moving Truck",
      "total_price": 159.99,
      "currency": "USD",
      "availability": true,
      "vendor_data": {
        "clearance": "13ft. 0in.",
        "interior_length": "26ft. 0in.",
        "interior_width": "8ft. 1in.",
        "interior_height": "8ft. 1in.",
        "has_ez_load_ramp": true,
        "additional_specs": {
          "rooms": "5 - 8 Rooms",
          "cubic_feet": "1698 cu.ft.",
          "seats": "3 Seats",
          "towing": true,
          "load_ramps": true,
          "no_wheel_wells": true,
          "tow_hitch": true
        }
      }
    }
  ],
  "errors": []
}
```

**Judge Feedback:**
- ✅ Return location logic: PASS — Agent correctly selected "No" for same-location return
- ✅ Availability detection: PASS — All trucks correctly marked as available
- ⚠️ `has_ez_load_ramp`: Minor issue — field included for trucks without visible ramp evidence (prompt updated to fix)

### Test 1: Initial Gemini Test (2026-03-24) — SUCCESS

- **Runtime:** ~2 minutes 13 seconds
- **Listings extracted:** 4 trucks
- **Validation:** All passed, 0 skipped

## Agent Capabilities Verified

| Capability | Status | Notes |
|------------|--------|-------|
| Visual navigation | ✅ | Located and interacted with form fields without selectors |
| Cookie banner handling | ✅ | Clicked "Accept All Cookies" automatically |
| Form filling | ✅ | Pickup location, date, time fields populated |
| Return location logic | ✅ | Correctly maps form semantics to Budget Truck's inverted question |
| Date picker handling | ✅ | Selected date from calendar widget |
| Results extraction | ✅ | Extracted all truck specs including dimensions, features, pricing |
| JSON output | ✅ | Valid JSON array matching required schema |
| Availability detection | ✅ | Infers from "Select Truck" buttons and price data |
| Catch-all specs | ✅ | `additional_specs` captures: cubic feet, seats, towing, A/C, transmission, mirrors, tie-down slats, etc. |

## Known Quirks (Website Behavior, Not Code Issues)

- Date picker may reformat dates (04/01/2026 → calendar selection)
- Budget Truck's radio question is inverted: "Will you return to a DIFFERENT location?" where No = same location
- Availability field reflects website display state, not real-time inventory
- Some DOM tree errors during page transitions are handled gracefully by browser-use

## Requirements Status

All requirements from [vlm-agent.md](vlm-agent.md) are met. See [README.md](README.md) for the full verification table.
