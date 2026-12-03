from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class WaitlistCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    email: EmailStr = Field(max_length=254)
    consent: Literal[True]
    website: str = Field(default="", max_length=200)


class WaitlistCreateResponse(BaseModel):
    message: str
