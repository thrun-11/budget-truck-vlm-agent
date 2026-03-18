# Engineer Task VLM Agent

**Type:** Take-home assessment task

**Time limit:** Your call

**Goal:** Prove you can build a VLM browser agent that fills a form and returns structured data

---

## What You Are Building

Two things:

1. **A simple input form** — user fills in search details and clicks Submit
2. **A VLM agent** — reads the form data, opens Budget Truck's website, fills their search form visually using AI, scrapes all truck listings, and returns structured results

---

## Part 1 — The Input Form

Build a simple form with these fields exactly:

| Field | Type |
| --- | --- |
| Pick Up Location | Text input (city, state or zip) |
| Return to same location | Radio — Yes / No |
| Drop Off Location | Text input (city, state or zip) |
| Pickup Date | Date picker |
| Pickup Time | Dropdown |
| Email | Email input |
| Submit button | "Get Rates" |

No styling required. Functional is enough.

---

## Part 2 — The VLM Agent

When the user clicks **Get Rates**, a backend agent must:

1. Open **https://www.budgettruck.com/** in a headless browser
2. Visually navigate the site using AI vision — **no hard-coded CSS selectors or XPaths**
3. Fill in the search form using the data the user submitted
4. Submit the search
5. Read the results page
6. Return all truck listings as structured JSON

---

## Required Output Format

Every truck listing must be returned in this structure:

```json
[
  {
    "provider_name": "Budget",
    "vehicle_class": "Cargo Van",
    "total_price": 280.00,
    "currency": "USD",
    "availability": true,
    "vendor_data": {
      "clearance": "8ft. 9in.",
      "interior_length": "11ft. 0in.",
      "interior_width": "4ft. 5in.",
      "interior_height": "6ft. 0in.",
      "has_ez_load_ramp": true
    }
  }
]
```

Rules:

- `provider_name`, `vehicle_class`, `total_price`, `currency` are **required** on every record
- Everything else (dimensions, ramp, add-ons) goes inside `vendor_data`
- Do not discard any detail visible on the results page
- Invalid records (missing required fields) must be skipped — not crash the system

---

## Tech Stack Required

| Layer | Technology |
| --- | --- |
| Backend | **FastAPI** (Python) |
| Data validation | **Pydantic v2** — strict input and output schemas |
| Agent orchestration | **LangGraph** |
| Browser automation | **Browser-Use (OSS)** + Playwright |
| AI vision model | **GPT-4o** |

You may add supporting libraries as needed.

---

## What We Will Evaluate

| Criteria | What we check |
| --- | --- |
| Zero selectors | Agent uses no hard-coded CSS or XPath for navigation |
| Self-healing | If an element is not found, agent retries automatically |
| Valid output | JSON matches required schema, Pydantic validates it |
| Clean code | Readable structure, proper separation of concerns |
| Error handling | If Budget's site fails, return a clear error — do not crash |

---

## Deliverable

- GitHub repo (public or shared)
- `README.md` with setup instructions and how to run
- Working demo — either a screen recording or live run

---

## Questions

Contact us before starting if anything is unclear.