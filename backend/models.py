from pydantic import BaseModel, Field
from typing import Literal, Optional

RobotStatus = Literal['patrol', 'alert', 'charging', 'online', 'offline']
Severity = Literal['alert', 'warning', 'info', 'system']
PatrolType = Literal['perimeter', 'zone', 'random']


class Position(BaseModel):
    x: float
    y: float


class Sensors(BaseModel):
    camera: bool
    motion: bool
    thermal: bool
    audio: bool


class Schedule(BaseModel):
    start: str
    end: str
    days: list[int]


class Robot(BaseModel):
    id: str
    name: str
    model: str
    status: RobotStatus
    battery: int
    zone: str
    last_seen: str
    ip_address: str
    serial_number: str
    position: Position
    sensors: Sensors
    schedule: Schedule
    patrol_type: PatrolType
    patrol_speed: int
    sensitivity: int
    connected: bool = False
    auth_key: str = Field(default='', exclude=True)  # never sent to frontend


class RobotSettingsUpdate(BaseModel):
    name: Optional[str] = None
    zone: Optional[str] = None
    patrol_type: Optional[PatrolType] = None
    patrol_speed: Optional[int] = None
    sensitivity: Optional[int] = None
    sensors: Optional[Sensors] = None
    schedule: Optional[Schedule] = None


class Notification(BaseModel):
    id: str
    severity: Severity
    message: str
    robot_name: Optional[str] = None
    zone: Optional[str] = None
    time: str
    read: bool = False


# --- WebSocket message schemas ---

class RobotTelemetry(BaseModel):
    """Robot → Backend: periodic status update"""
    type: Literal['telemetry']
    battery: int
    status: RobotStatus
    position: Position
    last_seen: Optional[str] = None


class RobotAlert(BaseModel):
    """Robot → Backend: triggered event"""
    type: Literal['alert']
    severity: Severity
    message: str


class RobotCommand(BaseModel):
    """Backend → Robot: command"""
    type: Literal['command']
    command: str
    params: dict = {}


class RobotCreate(BaseModel):
    name: str
    ip_address: str
    model: str = 'GuardBot X200'
    auth_key: str
