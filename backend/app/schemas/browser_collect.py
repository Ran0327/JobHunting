from pydantic import BaseModel, Field


class BrowserCollectRequest(BaseModel):
    keywords: str = ""
    city: str = "101010100"
    pages: int = Field(default=1, ge=1, le=5)
    maxDetails: int = Field(default=20, ge=1, le=50)
    delay: int = Field(default=1500, ge=800, le=10000)


class BrowserCollectResult(BaseModel):
    received: int
    inserted: int
    updated: int
