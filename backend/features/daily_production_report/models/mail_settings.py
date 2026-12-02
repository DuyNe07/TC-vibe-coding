"""Mail settings, one record (4.7)."""

from pydantic import Field

from backend.core.base import BaseEntity


class MailSettings(BaseEntity):
    greeting: str = Field(max_length=500)
    intro_template: str = Field(max_length=300)
    closing: str = Field(max_length=200)
    signature: str = Field(max_length=500)
    updated_by: str = ""
