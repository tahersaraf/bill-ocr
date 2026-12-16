from pydantic import BaseModel, Field


class Item(BaseModel):
    name: str = Field(
        description="Text from the Particulars column: the item and its size, "
        "e.g. '3/4 - Couple' or '75x40 Reducer'. Do not include the quantity."
    )
    size: str | None = Field(
        description="Only a weight written separately from the name, e.g. '1kg'. "
        "Usually null."
    )
    quantity: int = Field(
        description="The number in the Qty column. '50p' means 50 pieces, so 50."
    )
    rate: float | None = Field(
        description="The Rate column. null if that column is empty."
    )
    amount: float = Field(description="The number in the Amount column for this line.")


class Bill(BaseModel):
    date: str | None = Field(
        description="Date as written, in DD/MM/YY format. null if no date is visible."
    )
    items: list[Item]
    total: float | None = Field(
        description="The number written at the bottom of the Amount column. null if none."
    )