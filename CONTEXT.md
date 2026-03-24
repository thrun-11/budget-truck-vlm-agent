# CONTEXT.md — VLM Budget Truck Agent

> **Last updated:** 2026-03-24
> **Status:** Implementation complete, Gemini support added, ready for end-to-end testing  
> **Repo:** `/Users/arnodorian/budgetTruck`

---

## 1. What Is This Project?

A take-home assessment task to prove we can build a **VLM (Vision-Language Model) browser agent** that:

1. Takes user search input via a web form
2. Opens [budgettruck.com](https://www.budgettruck.com/) in a headless browser
3. **Visually** navigates and fills their search form using AI vision — **zero hardcoded CSS selectors or XPaths**
4. Scrapes all truck listings from the results page
5. Returns structured JSON validated by Pydantic v2

The full requirements spec lives in [`vlm-agent.md`](vlm-agent.md).

---

## 2. Tech Stack

| Layer               | Technology                              | Why                                   |
|---------------------|-----------------------------------------|---------------------------------------|
| Backend             | **FastAPI** (Python)                    | Required by spec                      |
| Data Validation     | **Pydantic v2** — strict schemas        | Required by spec                      |
| Agent Orchestration | **LangGraph** StateGraph                | Required by spec                      |
| Browser Automation  | **browser-use** (OSS) + **Playwright**  | Required by spec                      |
| AI Vision Model     | **Google Gemini 2.5 Flash** (primary) or **GPT-4o** (fallback) | Gemini: free tier, fast, vision-capable |
| Package Manager     | **uv**                                  | Fast, modern Python package manager   |
| Frontend            | Vanilla **HTML/CSS/JS**                 | No framework needed — form only       |

---

## 3. Project Structure

```
budgetTruck/
├── pyproject.toml          # uv project config + all dependencies
├── uv.lock                 # Lockfile (auto-generated)
├── .env                    # API keys (GOOGLE_API_KEY or OPENAI_API_KEY) — NOT committed
├── .env.example            # Template for .env
├── .gitignore              # Python/uv/IDE ignores
├── README.md               # Setup instructions, architecture, troubleshooting
├── CONTEXT.md              # ← THIS FILE — full project context
├── vlm-agent.md            # Original requirements spec (the task brief)
│
├── main.py                 # FastAPI entrypoint — serves form + /api/search
├── schemas.py              # Pydantic v2 models (input + output)
├── agent.py                # browser-use Agent wrapper + LLM (Gemini/GPT-4o) prompt
├── graph.py                # LangGraph StateGraph orchestration (3 nodes)
│
├── static/
│   └── index.html          # Dark-themed input form (vanilla HTML/JS)
│
└── .venv/                  # Virtual environment (auto-managed by uv)
```

---

## 4. Architecture & Data Flow

```
┌──────────────────────────────────────────────────────────────────┐
│                         USER (Browser)                           │
│  Opens http://localhost:8000 → fills form → clicks "Get Rates"   │
└──────────────────────────┬───────────────────────────────────────┘
                           │ POST /api/search (JSON)
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                     FastAPI  (main.py)                            │
│  - Validates input via SearchInput (Pydantic)                    │
│  - Invokes LangGraph workflow                                    │
│  - Returns TruckListingsResult (Pydantic)                        │
└──────────────────────────┬───────────────────────────────────────┘
                           │ workflow.ainvoke(initial_state)
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                  LangGraph StateGraph (graph.py)                  │
│                                                                   │
│  START → run_browser_agent ──→ validate_and_format → END         │
│                │         ↑                                        │
│                │ error   │ retry (up to 2×)                       │
│                └──→ increment_retry                               │
│                                                                   │
│  State: { search_input, raw_listings, validated_result,           │
│           error, retry_count }                                    │
└──────────────────────────┬───────────────────────────────────────┘
                           │ scrape_truck_listings()
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│               browser-use Agent (agent.py)                        │
│  - Builds natural-language task prompt (build_agent_task)         │
│  - Launches headless Chromium via Playwright                      │
│  - GPT-4o visually navigates budgettruck.com                     │
│  - Fills form, submits, extracts truck listings                  │
│  - Parses JSON from agent output (_parse_agent_output)           │
└──────────────────────────────────────────────────────────────────┘
```

---

## 5. File-by-File Details

### `schemas.py` — Pydantic v2 Models

**Input model:**
- `SearchInput` — validates form data: `pickup_location`, `return_same_location`, `dropoff_location` (optional), `pickup_date`, `pickup_time`, `email`

**Output models:**
- `TruckVendorData` — nested truck specs: `clearance`, `interior_length`, `interior_width`, `interior_height`, `has_ez_load_ramp`, plus `additional_specs: dict` (catch-all for any extra specs visible on the page)
- `TruckListing` — single truck: `provider_name` (required), `vehicle_class` (required), `total_price` (required), `currency` (required, default "USD"), `availability`, `vendor_data`
- `TruckListingsResult` — wrapper: `listings: list[TruckListing]`, `errors: list[str]` (tracks skipped/invalid records with reasons)

**Key decisions:**
- Required fields cause `ValidationError` on missing — caught per-record and skipped (not crash)
- `additional_specs` dict satisfies "do not discard any detail visible on the results page"
- `errors` array lets the frontend show what was dropped and why

---

### `agent.py` — browser-use Agent + LLM (Gemini/GPT-4o)

**Core function:** `build_agent_task(search_input) → str`
This is the **most critical piece** of the project. It generates a natural-language prompt that tells the VLM exactly what to do, step by step:

1. Navigate to `https://www.budgettruck.com/`
2. Fill the search form using **only visual understanding** (location, date, time, email)
3. Submit the search
4. Wait for results page to load
5. Extract ALL truck listings as a JSON array

The prompt includes the exact JSON schema the agent should return, with field descriptions and rules.

**Other functions:**
- `get_llm()` — returns `ChatGoogle(model="gemini-2.5-flash")` or `ChatOpenAI(model="gpt-4o")` based on available API key (Gemini prioritized)
- `scrape_truck_listings(search_input)` — creates a `BrowserSession(headless=True)`, runs the agent, parses output, always stops browser via `try/finally`
- `_parse_agent_output(raw_text)` — handles raw JSON arrays, markdown-wrapped code blocks, and single-object responses

**Config:**
- `max_steps=50` — enough room for the full navigation flow
- `headless=True` in production; set to `False` for visual debugging
- Browser security disabled (`disable_security=True`) for cross-origin compatibility
- **Gemini support:** Set `GOOGLE_API_KEY` in `.env` to use Gemini 2.5 Flash (recommended for testing)

---

### `graph.py` — LangGraph StateGraph

**State schema (`AgentState`):**
```python
search_input: dict        # Serialized SearchInput
raw_listings: list[dict]  # Raw dicts from browser agent
validated_result: dict    # Final TruckListingsResult
error: str | None         # Top-level error message
retry_count: int          # Current retry attempt
```

**3 nodes:**
1. `run_browser_agent` — calls `scrape_truck_listings()`, catches all exceptions, sets `error` on failure
2. `validate_and_format` — validates each raw listing through `TruckListing` Pydantic model, skips invalid records with logged reasons
3. `increment_retry` — bumps retry count, clears error, routes back to `run_browser_agent`

**Conditional edge:** `should_retry(state)`
- If `error` is set AND `retry_count < 2` → route to `increment_retry` (retry)
- Otherwise → route to `validate_and_format` (continue)

**Flow:**
```
START → run_browser_agent → [success?] → validate_and_format → END
                          → [error & retries < 2] → increment_retry → run_browser_agent
                          → [error & retries exhausted] → validate_and_format → END (with error in errors array)
```

---

### `main.py` — FastAPI Server

**Routes:**
- `GET /` → serves `static/index.html` (the form)
- `POST /api/search` → receives `SearchInput` JSON, runs LangGraph workflow, returns `TruckListingsResult`

**Key logic:**
- Business-rule validation: if `return_same_location=false` and no `dropoff_location`, returns 422
- LangGraph workflow is compiled once at startup (`build_graph()`)
- All exceptions caught at route level → returns 500 with readable message

---

### `static/index.html` — Frontend Form

**Design:** Dark theme, orange accents, Inter font
**Fields:**
1. Pick Up Location — text input
2. Return to Same Location — Yes/No radio buttons
3. Drop Off Location — text input (conditionally shown when "No" is selected)
4. Pickup Date — date picker (defaults to tomorrow)
5. Pickup Time — dropdown with 30-min intervals (7:00 AM – 6:00 PM)
6. Email — email input
7. "Get Rates" — submit button (orange gradient)

**Behavior:**
- Radio toggle shows/hides drop-off field
- Form submits via `fetch()` (no page refresh)
- Shows spinner with "Agent is navigating Budget Truck… This may take 30–60 seconds."
- Renders truck listing cards with specs, price, availability badge
- Shows skipped-record warnings in a collapsible `<details>` section
- Displays errors in a red error box

**No external dependencies** — vanilla HTML/CSS/JS only.

---

## 6. Error Handling Strategy

| Scenario | Handler | Behavior |
|---|---|---|
| Budget Truck site down/unreachable | `run_browser_agent` node | Catches exception → retries up to 2× → returns error message |
| Form field not found by agent | `browser-use` self-healing | Agent retries visually → if fails after `max_steps`, graph retries |
| Agent returns unparseable output | `_parse_agent_output()` | `json.JSONDecodeError` → raises `ValueError` → graph retries |
| Individual listing missing required fields | `validate_and_format` node | `ValidationError` caught per-record → skipped, reason logged in `errors` array |
| Invalid user input (missing dropoff) | FastAPI route | Returns `422` with clear message before agent runs |
| General unexpected error | FastAPI route | Returns `500` with readable message (no stack trace to user) |

---

## 7. Required Output Format

Every truck listing must match this structure:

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

**Rules:**
- `provider_name`, `vehicle_class`, `total_price`, `currency` are **required** on every record
- Everything else goes inside `vendor_data`
- Invalid records (missing required fields) are skipped — system does not crash
- `errors` array lists all skipped records with reasons

---

## 8. Evaluation Criteria (from spec)

| Criteria | How We Meet It |
|---|---|
| **Zero selectors** | `build_agent_task()` uses only natural language — no CSS/XPath anywhere |
| **Self-healing** | LangGraph retries up to 2× on failure; browser-use has built-in retry logic |
| **Valid output** | Pydantic v2 validates every record; invalid ones skipped with reason |
| **Clean code** | 4-file separation: schemas → agent → graph → main |
| **Error handling** | 6 failure scenarios covered (see table above) |

---

## 9. What's Been Done So Far

### ✅ Completed
- [x] Requirements analysis (`vlm-agent.md` fully reviewed)
- [x] Implementation plan created and approved
- [x] Project initialized with `uv init` + dependencies installed (`uv sync`)
- [x] Playwright Chromium browser installed (`uv run playwright install chromium`)
- [x] `pyproject.toml` — all 7 dependencies declared
- [x] `.env.example` — API key template
- [x] `.gitignore` — Python/uv/IDE ignores
- [x] `schemas.py` — all Pydantic v2 models (SearchInput, TruckVendorData, TruckListing, TruckListingsResult)
- [x] `agent.py` — browser-use agent with GPT-4o prompt, output parsing, browser lifecycle management
- [x] `graph.py` — LangGraph StateGraph with 3 nodes, conditional retry edges
- [x] `main.py` — FastAPI server with form serving and /api/search endpoint
- [x] `static/index.html` — dark-themed form with all 6 fields, loading state, results renderer
- [x] `README.md` — setup instructions, architecture, troubleshooting
- [x] `.env` — user's OpenAI API key configured
- [x] Server verified starting on port 8000
- [x] Frontend form verified in browser — dark theme, all fields, toggle logic works

### 🔲 Not Yet Done
- [ ] End-to-end test with the VLM agent (requires API key charges — GPT-4o vision calls)
- [ ] Screen recording / demo video of the agent running
- [ ] Push to GitHub (public/shared repo)

---

## 10. How to Run

```bash
# Install dependencies
uv sync

# Install browser
uv run playwright install chromium

# Configure API key
cp .env.example .env
# Add your OPENAI_API_KEY to .env

# Start server
uv run uvicorn main:app --reload --port 8000

# Open http://localhost:8000
```

**For visual debugging** (watch the agent work):
Change `headless=True` → `headless=False` in `agent.py` line 123.

---

## 11. Known Issues & Notes

1. **Stale processes:** A previous implementation left old Python processes on port 8000. If the wrong form shows up, kill stale processes: `lsof -i :8000 | grep LISTEN` then `kill -9 <PID>`.

2. **Agent runtime:** Each search takes ~30–60 seconds because the VLM needs to visually process multiple page screenshots during navigation.

3. **Budget Truck site changes:** If Budget Truck redesigns their website, the agent prompt in `build_agent_task()` may need updating. However, since we use natural language (not selectors), the agent is more resilient to minor UI changes.

4. **Browser config:** The `BrowserSession` uses `disable_security=True` for cross-origin compatibility. This is safe for scraping but should be understood.

5. **API costs:**
   - **Gemini 2.5 Flash:** Free tier available (up to 100 requests/minute), paid tier ~$0.075 per 1M input tokens
   - **GPT-4o:** ~$0.10–0.50 per search depending on steps (multiple vision API calls)

6. **LLM selection:** `get_llm()` prioritizes `GOOGLE_API_KEY` if set, otherwise falls back to `OPENAI_API_KEY`. Set both to test both models.

---

## 12. Dependencies (from pyproject.toml)

```
fastapi>=0.115.0          # Web framework
uvicorn[standard]>=0.30.0 # ASGI server
browser-use>=0.2.0        # VLM browser automation (core)
langchain-openai>=0.3.0   # LLM utilities (browser-use dependency)
langgraph>=0.3.0          # Agent orchestration graph
pydantic>=2.0.0           # Data validation
python-dotenv>=1.0.0      # .env file loading
```

Transitive dependencies include: `playwright`, `google-genai` (for Gemini), `openai`, `httpx`, and ~280 others (see `uv.lock`).

**Note:** The `browser-use` library provides native LLM wrappers for both Google Gemini (`browser_use.llm.google.chat.ChatGoogle`) and OpenAI (`browser_use.llm.openai.chat.ChatOpenAI`), so we don't need `langchain-openai` directly.
