from datetime import datetime

from pydantic import BaseModel


class BrowserSessionOut(BaseModel):
    novncPort: int
    password: str
    expiresAt: datetime
