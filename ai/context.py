from dataclasses import dataclass
from typing import Literal

@dataclass
class HotelContext:
    user_type: Literal["guest", "customer", "admin"]