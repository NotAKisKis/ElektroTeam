from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

QUEUE_NAME = "elektro.order.completed"
MAX_INTEGER = 2**63 - 1


class OrderCompleted(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: Literal["order.completed"]
    order_id: int = Field(strict=True, ge=1, le=MAX_INTEGER)
    completed_at: AwareDatetime
    total_grosz: int = Field(strict=True, ge=0, le=MAX_INTEGER)


class StatisticsReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    completed_count: int = Field(strict=True, ge=0)
    revenue_grosz: int = Field(strict=True, ge=0)
