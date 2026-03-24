"""
Browser-Use agent wrapper.

Contains the VLM browser agent that navigates budgettruck.com,
fills the search form using AI vision (zero selectors), and
extracts truck listing data as structured JSON.
"""

import json
import logging
import os

from browser_use import Agent, BrowserSession
from browser_use.llm.google.chat import ChatGoogle
from browser_use.llm.openai.chat import ChatOpenAI
from dotenv import load_dotenv

from schemas import SearchInput

load_dotenv()
logger = logging.getLogger(__name__)


# ── LLM Configuration ────────────────────────────────────────────


def get_llm():
    """
    Returns an LLM configured for vision tasks.
    Prioritizes Google Gemini if GOOGLE_API_KEY is set, otherwise uses OpenAI.
    """
    google_api_key = os.getenv("GOOGLE_API_KEY")
    openai_api_key = os.getenv("OPENAI_API_KEY")

    # Prefer Gemini if available (cheaper/free tier for testing)
    if google_api_key:
        logger.info("Using Google Gemini model (gemini-2.5-flash)")
        return ChatGoogle(
            model="gemini-2.5-flash",
            api_key=google_api_key,
            temperature=0.5,
        )

    # Fallback to OpenAI
    if openai_api_key:
        logger.info("Using OpenAI GPT-4o")
        return ChatOpenAI(model="gpt-4o", api_key=openai_api_key)

    raise ValueError(
        "No API key configured. Set either GOOGLE_API_KEY or OPENAI_API_KEY in .env"
    )


# ── Agent Task Prompt ─────────────────────────────────────────────


def build_agent_task(search_input: SearchInput) -> str:
    """Constructs the natural-language task prompt for browser-use.

    This is the CORE of the project — it tells the VLM exactly what
    to do without any hardcoded CSS selectors or XPaths.
    """

    # Build location-specific instructions
    # Note: Budget Truck asks "Will you return to a DIFFERENT location?"
    # So: return_same_location=True means select "No" on their radio button
    if search_input.return_same_location:
        location_instructions = (
            f'- Find the pickup location field and type: "{search_input.pickup_location}"\n'
            "- Select the matching suggestion from the dropdown if one appears\n"
            '- When asked "Will you return to a different location?", select "No" (same as pickup)\n'
            "- Do NOT enter a separate drop-off location\n"
        )
    else:
        location_instructions = (
            f'- Find the pickup location field and type: "{search_input.pickup_location}"\n'
            "- Select the matching suggestion from the dropdown if one appears\n"
            '- When asked "Will you return to a different location?", select "Yes" (different location)\n'
            f'- Find the drop-off location field and type: "{search_input.dropoff_location}"\n'
            "- Select the matching suggestion from the dropdown if one appears\n"
        )

    task = f"""You are a browser automation agent. Your job is to search for truck
rentals on the Budget Truck website and extract ALL available listings.

STEP 1 — Navigate
Go to https://www.budgettruck.com/

STEP 2 — Fill the search form
Use ONLY visual understanding to locate form fields. Do NOT use CSS
selectors or XPath. Look at the page visually and find each field:

{location_instructions}
- Find the pickup date field and set it to: {search_input.pickup_date}
- Find the pickup time field/dropdown and select: {search_input.pickup_time}
- If there is an email field visible on the form, enter: {search_input.email}

STEP 3 — Submit
Click the search / "Get Rates" / submit button to trigger the search.

STEP 4 — Wait for results
Wait for the results page to fully load. Look for truck listing cards
or a results section showing available trucks.

STEP 5 — Extract ALL truck listings
For EACH truck shown on the results page, extract this data as a JSON object:

{{
  "provider_name": "Budget",
  "vehicle_class": "<truck type/size name, e.g. 12' Truck, Cargo Van>",
  "total_price": <total price as a number, no $ sign>,
  "currency": "USD",
  "availability": <true if truck has a price and "Select Truck" button or similar action button visible, false if marked "unavailable" or no action button>,
  "vendor_data": {{
    "clearance": "<if shown>",
    "interior_length": "<if shown>",
    "interior_width": "<if shown>",
    "interior_height": "<if shown>",
    "has_ez_load_ramp": <ONLY include if explicitly shown on the page for that truck - look for "EZ Load Ramp", "loading ramp", or ramp icon/text. If not explicitly visible, OMIT this field entirely. Do NOT assume all trucks have ramps.>,
    "additional_specs": {{<any other visible specs as key-value pairs>}}
  }}
}}

IMPORTANT RULES:
- provider_name is always "Budget" since this is budgettruck.com
- Capture EVERY detail visible on the page for each truck
- Do NOT discard any information shown on the results page
- If a spec field is not visible for a truck, OMIT it from vendor_data - do NOT include fields with guessed values
- CRITICAL: Only include has_ez_load_ramp if you can see explicit evidence of a ramp for that specific truck
- Return the result as a JSON array of objects (one per truck)
- Do NOT wrap the JSON in markdown code blocks
"""
    return task


# ── Main Scraper Function ─────────────────────────────────────────


async def scrape_truck_listings(search_input: SearchInput) -> list[dict]:
    """Runs the browser-use agent to navigate budgettruck.com,
    fill the search form, and scrape truck listings.

    Returns a list of raw dicts (one per truck listing).
    """
    browser = BrowserSession(
        headless=True,
        disable_security=True,
    )

    try:
        agent = Agent(
            task=build_agent_task(search_input),
            llm=get_llm(),
            browser=browser,
            max_steps=50,
        )

        result = await agent.run()

        # Extract the final result from the agent's output
        raw_text = result.final_result()

        if not raw_text:
            raise ValueError("Agent returned empty output — no listings found")

        return _parse_agent_output(raw_text)

    finally:
        await browser.stop()


def _parse_agent_output(raw_text: str) -> list[dict]:
    """Parses the agent's text output into a list of dicts.

    Handles common LLM output patterns:
    - Raw JSON arrays
    - JSON wrapped in markdown code fences
    - Single-object responses (wraps in a list)
    """
    cleaned = raw_text.strip()

    # Strip markdown code fences if present
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first line (```json) and last line (```)
        cleaned = "\n".join(lines[1:-1]).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse agent output as JSON: {e}")
        logger.error(f"Raw output was: {raw_text[:500]}")
        raise ValueError(f"Agent returned unparseable output: {str(e)}")

    # Normalize to a list
    if isinstance(parsed, list):
        return parsed
    elif isinstance(parsed, dict):
        # Agent might return {"listings": [...]} or a single listing
        if "listings" in parsed:
            return parsed["listings"]
        return [parsed]
    else:
        raise ValueError(f"Unexpected agent output type: {type(parsed)}")
