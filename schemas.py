"""
Pydantic v2 schemas for input validation and output formatting.

Input:  SearchInput — validates the form data submitted by the user.
Output: TruckListing, TruckVendorData, TruckListingsResult — validates
        and structures the scraped truck listings.
"""

from pydantic import BaseModel, Field
from typing import Optional


# ── Input Schema ──────────────────────────────────────────────────


class SearchInput(BaseModel):
    """Validates the form data submitted by the user."""

    pickup_location: str = Field(
        ..., min_length=2, description="City, state or zip code"
    )
    return_same_location: bool = Field(
        ..., description="True = return to same pickup location"
    )
    dropoff_location: Optional[str] = Field(
        None, description="Required only when return_same_location is False"
    )
    pickup_date: str = Field(
        ..., description="Date in YYYY-MM-DD format"
    )
    pickup_time: str = Field(
        ..., description="Time slot, e.g. '10:00 AM'"
    )
    email: str = Field(
        ..., description="User email address"
    )


# ── Output Schemas ────────────────────────────────────────────────


class TruckVendorData(BaseModel):
    """Nested truck specifications.
    Captures ALL visible details from the results page.
    """

    clearance: Optional[str] = None
    interior_length: Optional[str] = None
    interior_width: Optional[str] = None
    interior_height: Optional[str] = None
    has_ez_load_ramp: Optional[bool] = None
    # Catch-all for any extra specs shown on the page that
    # don't map to the fields above.
    additional_specs: Optional[dict] = Field(
        default=None,
        description="Any other visible specs not covered by explicit fields",
    )


class TruckListing(BaseModel):
    """A single truck listing.

    Required fields (provider_name, vehicle_class, total_price, currency)
    will cause a ValidationError when missing — the caller catches that
    per-record and skips, rather than crashing the whole result.
    """

    provider_name: str
    vehicle_class: str
    total_price: float
    currency: str = "USD"
    availability: Optional[bool] = True
    vendor_data: Optional[TruckVendorData] = None


class TruckListingsResult(BaseModel):
    """Wrapper returned to the frontend via the API."""

    listings: list[TruckListing] = []
    errors: list[str] = Field(
        default=[],
        description="Human-readable messages for skipped / invalid records",
    )
