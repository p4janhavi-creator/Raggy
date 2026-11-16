from typing import Any

from pydantic import BaseModel, ConfigDict


class ComponentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    name: str
    description: str
    attributes: dict[str, Any]
