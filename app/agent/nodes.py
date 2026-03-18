import asyncio
import json
import re
from typing import TypedDict, List
from langchain_openai import ChatOpenAI
from app.schemas import TruckListing, VendorData
from app.agent.browser_use import BrowserManager


class AgentState(TypedDict):
    search_data: dict
    listings: List[dict]
    error: str
    current_step: str


async def navigate_to_budget_truck(state: AgentState, browser: BrowserManager) -> AgentState:
    """Navigate to Budget Truck website."""
    try:
        await browser.navigate("https://www.budgettruck.com/")
        return {"current_step": "navigated"}
    except Exception as e:
        return {"error": f"Failed to navigate: {str(e)}"}


async def fill_search_form(state: AgentState, browser: BrowserManager) -> AgentState:
    """Fill the search form with user data."""
    try:
        search_data = state["search_data"]

        # Fill pick-up location
        await browser.fill_field("Pick Up Location input", search_data["pick_up_location"])

        # Select return to same location radio
        if search_data["return_to_same_location"]:
            await browser.click_element("Return to same location: Yes radio button")
        else:
            await browser.click_element("Return to same location: No radio button")
            # Fill drop-off location if different
            if search_data.get("drop_off_location"):
                await browser.fill_field("Drop Off Location input", search_data["drop_off_location"])

        # Fill pickup date
        await browser.fill_field("Pickup Date input", search_data["pickup_date"])

        # Select pickup time from dropdown
        await browser.select_option("Pickup Time dropdown", search_data["pickup_time"])

        return {"current_step": "form_filled"}
    except Exception as e:
        return {"error": f"Failed to fill form: {str(e)}"}


async def submit_search(state: AgentState, browser: BrowserManager) -> AgentState:
    """Submit the search form."""
    try:
        await browser.click_element("Get Rates button")
        # Wait for results page to load
        await asyncio.sleep(5)
        return {"current_step": "search_submitted"}
    except Exception as e:
        return {"error": f"Failed to submit search: {str(e)}"}


async def scrape_listings(state: AgentState, browser: BrowserManager) -> AgentState:
    """Scrape truck listings from results page."""
    try:
        content = await browser.get_page_content()
        llm = ChatOpenAI(model="gpt-4o", temperature=0.1)

        prompt = f"""Extract all truck listings from this HTML content. For each truck, extract:
- Vehicle class/name
- Total price
- Clearance height
- Interior dimensions (length, width, height)
- Whether it has EZ load ramp
- Availability status

Return the data as a JSON array with this exact structure:
[
  {{
    "vehicle_class": "Cargo Van",
    "total_price": 280.00,
    "vendor_data": {{
      "clearance": "8ft. 9in.",
      "interior_length": "11ft. 0in.",
      "interior_width": "4ft. 5in.",
      "interior_height": "6ft. 0in.",
      "has_ez_load_ramp": true
    }}
  }}
]

HTML Content:
{content[:15000]}

Return ONLY valid JSON. No other text."""

        response = await llm.ainvoke(prompt)
        json_str = response.content.strip()

        # Extract JSON from response (handle markdown code blocks)
        json_match = re.search(r'\[\s*\{{.*\}}\s*\]', json_str, re.DOTALL)
        if json_match:
            json_str = json_match.group()

        listings_data = json.loads(json_str)

        # Convert to TruckListing objects
        listings = []
        for item in listings_data:
            try:
                vendor_data = None
                if "vendor_data" in item:
                    vendor_data = VendorData(**item["vendor_data"])

                listing = TruckListing(
                    provider_name="Budget",
                    vehicle_class=item.get("vehicle_class", "Unknown"),
                    total_price=float(item.get("total_price", 0)),
                    currency="USD",
                    availability=item.get("availability", True),
                    vendor_data=vendor_data
                )
                listings.append(listing.model_dump())
            except Exception:
                # Skip invalid records
                continue

        return {"listings": listings, "current_step": "listings_scraped"}
    except Exception as e:
        return {"error": f"Failed to scrape listings: {str(e)}", "listings": []}


def should_continue(state: AgentState) -> str:
    """Determine next step based on current state."""
    if state.get("error"):
        return "error"

    step = state.get("current_step", "")

    if step == "navigated":
        return "fill_form"
    elif step == "form_filled":
        return "submit_search"
    elif step == "search_submitted":
        return "scrape_listings"
    elif step == "listings_scraped":
        return "end"

    return "end"
