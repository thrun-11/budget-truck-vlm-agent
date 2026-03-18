import pytest
from pydantic import ValidationError
from app.schemas import SearchRequest, TruckListing, VendorData


def test_search_request_valid():
    req = SearchRequest(
        pick_up_location="90210",
        return_to_same_location=True,
        drop_off_location=None,
        pickup_date="2024-12-01",
        pickup_time="10:00 AM",
        email="test@example.com"
    )
    assert req.pick_up_location == "90210"


def test_search_request_drop_off_required_when_not_same():
    with pytest.raises(ValidationError) as exc_info:
        SearchRequest(
            pick_up_location="90210",
            return_to_same_location=False,
            drop_off_location=None,
            pickup_date="2024-12-01",
            pickup_time="10:00 AM",
            email="test@example.com"
        )
    assert "drop_off_location" in str(exc_info.value)


def test_truck_listing_required_fields():
    listing = TruckListing(
        provider_name="Budget",
        vehicle_class="Cargo Van",
        total_price=280.00,
        currency="USD",
        availability=True
    )
    assert listing.provider_name == "Budget"


def test_vendor_data_optional_fields():
    vendor = VendorData(
        clearance="8ft. 9in.",
        interior_length="11ft. 0in.",
        interior_width="4ft. 5in.",
        interior_height="6ft. 0in.",
        has_ez_load_ramp=True
    )
    assert vendor.has_ez_load_ramp == True
