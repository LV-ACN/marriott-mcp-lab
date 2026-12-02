"""Synthetic Marriott data (not real guests, members or rates)."""
MEMBERS = {
    "MBR-001": {"name": "A. Rao", "tier": "Gold", "points": 42500, "nights_ytd": 31},
    "MBR-002": {"name": "J. Smith", "tier": "Platinum", "points": 118200, "nights_ytd": 58},
    "MBR-003": {"name": "L. Moreau", "tier": "Titanium", "points": 301900, "nights_ytd": 83},
}
TIERS = {
    "Member":   {"late_checkout": None,    "welcome_gift": None},
    "Silver":   {"late_checkout": None,    "welcome_gift": None},
    "Gold":     {"late_checkout": "14:00", "welcome_gift": "points"},
    "Platinum": {"late_checkout": "16:00", "welcome_gift": "breakfast|points|amenity"},
    "Titanium": {"late_checkout": "16:00", "welcome_gift": "breakfast|points|amenity"},
}
PROPERTIES = {
    "HYDMC": {"name": "Hyderabad Marriott Hotel & Convention Centre", "brand": "Marriott", "region": "APEC", "currency": "INR", "bar": 9800.0},
    "LONCY": {"name": "Courtyard London City Airport", "brand": "Courtyard", "region": "EMEA", "currency": "GBP", "bar": 164.0},
    "DXBJW": {"name": "JW Marriott Marquis Dubai", "brand": "JW Marriott", "region": "EMEA", "currency": "AED", "bar": 690.0},
}
RESERVATIONS = {
    "84213377": {"member_id": "MBR-003", "property": "LONCY", "arrival": "2026-12-01", "departure": "2026-12-04", "rate_plan": "FLEX"},
    "84213378": {"member_id": "MBR-001", "property": "HYDMC", "arrival": "2026-12-10", "departure": "2026-12-12", "rate_plan": "PREPAY"},
}
