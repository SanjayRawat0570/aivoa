"""Pydantic request/response schemas."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


# ---------- HCP ----------
class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    institution: Optional[str] = None
    email: Optional[str] = None
    segment: Optional[str] = None


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


# ---------- Interaction ----------
class InteractionBase(BaseModel):
    hcp_id: Optional[int] = None
    hcp_name: Optional[str] = None  # form can pass a name; backend resolves/creates
    interaction_type: str = "Meeting"
    channel: Optional[str] = None
    interaction_date: Optional[datetime] = None
    interaction_time: Optional[str] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    sentiment: Optional[str] = None
    notes: Optional[str] = None


class InteractionCreate(InteractionBase):
    # When true the backend runs the LLM enrichment pipeline on the notes/topics.
    enrich: bool = True
    source: str = "form"


class InteractionUpdate(BaseModel):
    interaction_type: Optional[str] = None
    channel: Optional[str] = None
    interaction_date: Optional[datetime] = None
    interaction_time: Optional[str] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    notes: Optional[str] = None
    summary: Optional[str] = None
    sentiment: Optional[str] = None
    products_discussed: Optional[str] = None
    key_topics: Optional[str] = None
    follow_up_required: Optional[bool] = None
    follow_up_notes: Optional[str] = None
    re_enrich: bool = False


class InteractionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hcp_id: int
    interaction_type: str
    channel: Optional[str]
    interaction_date: Optional[datetime]
    interaction_time: Optional[str]
    attendees: Optional[str]
    topics_discussed: Optional[str]
    materials_shared: Optional[str]
    samples_distributed: Optional[str]
    outcomes: Optional[str]
    follow_up_actions: Optional[str]
    notes: Optional[str]
    summary: Optional[str]
    sentiment: Optional[str]
    products_discussed: Optional[str]
    key_topics: Optional[str]
    follow_up_required: bool
    follow_up_notes: Optional[str]
    source: Optional[str]
    created_at: datetime
    updated_at: datetime


# ---------- Follow-up ----------
class FollowUpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hcp_id: int
    interaction_id: Optional[int]
    due_date: Optional[datetime]
    action: str
    status: str
    created_at: datetime


# ---------- Chat / Agent ----------
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    hcp_id: Optional[int] = None
    history: List[ChatMessage] = []


class ToolCallLog(BaseModel):
    tool: str
    args: dict
    result: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    tool_calls: List[ToolCallLog] = []
    llm_enabled: bool = True
    # Fields extracted from the message to auto-fill the left-hand form.
    form_patch: dict = {}
    suggested_follow_ups: List[str] = []
