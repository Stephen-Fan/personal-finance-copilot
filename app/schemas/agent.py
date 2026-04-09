from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field, model_validator


class AgentImageInput(BaseModel):
    image_url: Optional[str] = None
    image_base64: Optional[str] = None
    mime_type: str = "image/png"

    @model_validator(mode="after")
    def validate_source(self) -> "AgentImageInput":
        if not self.image_url and not self.image_base64:
            raise ValueError("image_url or image_base64 is required")
        return self


class AgentQueryRequest(BaseModel):
    query: str
    images: list[AgentImageInput] = Field(default_factory=list)
    verification_token: Optional[str] = None
    debug_planner: bool = False
    enable_speech: bool = False
    speech_voice: str = "alloy"
    speech_format: str = "mp3"


class AgentToolOutput(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    result: dict[str, Any]


class AgentQueryResponse(BaseModel):
    answer: str
    tool_outputs: list[AgentToolOutput]
    planner_debug: Optional[dict[str, Any]] = None
    speech_mime_type: Optional[str] = None
    speech_model: Optional[str] = None
    speech_voice: Optional[str] = None
    speech_file_path: Optional[str] = None
    speech_download_url: Optional[str] = None
