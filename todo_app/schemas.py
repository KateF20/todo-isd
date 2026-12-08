from pydantic import BaseModel


class ItemCreate(BaseModel):
    title: str
    description: str | None = None
    completed: bool = False


class ItemUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    completed: bool | None = None


# no delete cuz it doesn't carry any data and therefore doesn't need schema


class Item(ItemCreate):
    id: int
