from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from enum import Enum
import time
import uuid

class TaskType(str, Enum):
    WASM_EXECUTE = "WASM_EXECUTE"
    DATA_PROCESS = "DATA_PROCESS"
    WEB_SCRAPE = "WEB_SCRAPE"

class TaskAssignment(BaseModel):
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_type: TaskType
    input_data: Dict[str, Any]
    container_image: Optional[str] = None
    constraints: Dict[str, Any] = {}
    redundancy_index: int = 0
    created_at: float = Field(default_factory=time.time)

class TaskResult(BaseModel):
    task_id: str
    worker_id: str
    status: str  # "SUCCESS", "FAILURE"
    result_data: Dict[str, Any]
    telemetry: Dict[str, Any] = {}
    timestamp: float = Field(default_factory=time.time)

class Heartbeat(BaseModel):
    worker_id: str
    status: str
    capabilities: List[str]
    reputation_score: Optional[float] = None
