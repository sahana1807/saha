"""Pydantic models for WebGuard REST API."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class TargetCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    url: str = Field(..., min_length=7, max_length=300)
    description: str = Field(default="", max_length=500)
    environment_note: str = Field(default="Local Lab (127.0.0.1 / WSL)", max_length=200)


class TargetOut(BaseModel):
    id: int
    name: str
    url: str
    scheme: str
    host: str
    port: int
    description: str
    environment_note: str
    created_at: str


class AssessmentCreate(BaseModel):
    target_id: int
    title: str = Field(..., min_length=2, max_length=160)
    assessor_name: str = Field(default="Student Researcher", max_length=100)
    overall_note: str = Field(default="", max_length=1000)


class AssessmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    assessor_name: str | None = Field(default=None, max_length=100)
    overall_note: str | None = Field(default=None, max_length=1000)


class RawHeadersInput(BaseModel):
    raw_headers: str = Field(..., min_length=5, max_length=50000)


class WiresharkObservationCreate(BaseModel):
    frame_number: int | None = Field(default=None, ge=1)
    timestamp: str = Field(default="", max_length=40)
    source_ip: str = Field(default="127.0.0.1", max_length=64)
    source_port: int | None = Field(default=None, ge=1, le=65535)
    destination_ip: str = Field(default="127.0.0.1", max_length=64)
    destination_port: int | None = Field(default=None, ge=1, le=65535)
    protocol: str = Field(default="TCP", min_length=1, max_length=20)
    display_filter: str = Field(default="tcp.port == 8000", max_length=120)
    packet_summary: str = Field(..., min_length=2, max_length=300)
    observation: str = Field(..., min_length=3, max_length=1000)
    wsl_note: str = Field(default="", max_length=400)


class TargetValidateRequest(BaseModel):
    url: str


class ApiMessage(BaseModel):
    message: str
    detail: dict[str, Any] | None = None
