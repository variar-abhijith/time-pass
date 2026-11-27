from pydantic import BaseModel, Field
from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Optional

class PurchaseRequest(BaseModel):
    requestId: UUID = Field(default_factory=uuid4)
    requester: str = Field(min_length=2, max_length=80)
    department: str
    vendorName: Optional[str] = None
    amount: float = Field(gt=0)
    currency: str = "INR"
    category: Optional[str] = None
    description: Optional[str] = None
    submittedAt: datetime = Field(
     default_factory=lambda: datetime.now(timezone.utc))