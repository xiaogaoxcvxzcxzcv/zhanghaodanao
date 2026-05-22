"""Request schemas for browser environment APIs."""

from typing import Optional

from pydantic import BaseModel, Field


class BrowserAccountCreate(BaseModel):
    platform: str
    display_name: Optional[str] = None
    purpose: list[str] = Field(default_factory=lambda: ["collect", "download"])
    home_url: Optional[str] = None
    keep_open: bool = False
    notes: Optional[str] = None


class BrowserAccountUpdate(BaseModel):
    display_name: Optional[str] = None
    purpose: Optional[list[str]] = None
    home_url: Optional[str] = None
    keep_open: Optional[bool] = None
    login_status: Optional[str] = None
    notes: Optional[str] = None


class BrowserOpenRequest(BaseModel):
    url: Optional[str] = None
    focus: bool = True


class BrowserStatusUpdate(BaseModel):
    login_status: Optional[str] = None
    session_status: Optional[str] = None
    message: Optional[str] = None
    cookie_count: Optional[int] = None
    current_url: Optional[str] = None


class BrowserActionRequest(BaseModel):
    account_id: str
    platform: str
    action: str
    url: Optional[str] = None
    options: dict = Field(default_factory=dict)


class BrowserJobStatusUpdate(BaseModel):
    status: str
    result: Optional[dict] = None
    error: Optional[str] = None
    message: Optional[str] = None


class BrowserJobResultSubmit(BaseModel):
    status: str = "success"
    result: dict = Field(default_factory=dict)
    error: Optional[str] = None
    message: Optional[str] = None
