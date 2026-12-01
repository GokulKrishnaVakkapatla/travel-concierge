from dataclasses import dataclass, asdict
from datetime import date
from typing import Any

@dataclass(frozen=True)
class Trip:
    origin: str
    destination: str
    departure: str
    returning: str
    travelers: int
    budget: float
    currency: str = "USD"

    def validate(self, today: date | None = None):
        today = today or date.today()
        start, end = date.fromisoformat(self.departure), date.fromisoformat(self.returning)
        if start < today or end <= start:
            raise ValueError("Departure must be today or later; return must follow departure")
        if (end-start).days > 30:
            raise ValueError("Trips are limited to 30 nights")
        if isinstance(self.travelers, bool) or not isinstance(self.travelers, int) or not 1 <= self.travelers <= 12:
            raise ValueError("Travelers must be an integer from 1 to 12")
        import math
        if isinstance(self.budget, bool) or not math.isfinite(self.budget) or self.budget <= 0:
            raise ValueError("Budget must be finite and positive")
        if self.currency != "USD":
            raise ValueError("This implementation requires USD; no implicit FX conversion")
        if not self.origin.strip() or not self.destination.strip():
            raise ValueError("Origin and destination are required")
        return self

    @property
    def nights(self):
        return (date.fromisoformat(self.returning)-date.fromisoformat(self.departure)).days

    def dict(self) -> dict[str, Any]:
        return asdict(self)
