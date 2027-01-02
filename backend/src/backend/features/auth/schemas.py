from pydantic import BaseModel, Field


class CurrentUser(BaseModel):
    id: str = Field(min_length=1)
    name: str
    email: str
    email_verified: bool = Field(alias="emailVerified")
