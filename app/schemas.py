from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List


class SearchRequest(BaseModel):
    pick_up_location: str = Field(..., min_length=1, description="City, state or zip code")
    return_to_same_location: bool = Field(..., description="Whether to return to same location")
    drop_off_location: Optional[str] = Field(None, description="Drop off location if different")
    pickup_date: str = Field(..., description="Pickup date in YYYY-MM-DD format")
    pickup_time: str = Field(..., description="Pickup time")
    email: str = Field(..., description="User email address")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        if "@" not in v or "." not in v:
            raise ValueError("Invalid email format")
        return v

    @model_validator(mode="after")
    def validate_drop_off_required(self):
        if not self.return_to_same_location and not self.drop_off_location:
            raise ValueError("drop_off_location is required when return_to_same_location is false")
        return self


class VendorData(BaseModel):
    clearance: Optional[str] = None
    interior_length: Optional[str] = None
    interior_width: Optional[str] = None
    interior_height: Optional[str] = None
    has_ez_load_ramp: Optional[bool] = None


class TruckListing(BaseModel):
    provider_name: str = Field(..., description="Truck provider name")
    vehicle_class: str = Field(..., description="Vehicle class/category")
    total_price: float = Field(..., description="Total price")
    currency: str = Field(default="USD", description="Currency code")
    availability: bool = Field(default=True, description="Whether truck is available")
    vendor_data: Optional[VendorData] = Field(None, description="Additional vendor data")


class SearchResponse(BaseModel):
    success: bool = True
    listings: List[TruckListing] = []
    error: Optional[str] = None
