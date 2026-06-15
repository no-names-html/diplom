import uuid
from datetime import datetime
from fastapi import WebSocket
from models import Robot, Notification, Position, Sensors, Schedule


class ConnectionManager:
    def __init__(self):
        # Frontend browser clients — broadcast updates to all
        self.frontend_clients: list[WebSocket] = []
        # Robot connections — one WebSocket per robot id
        self.robot_connections: dict[str, WebSocket] = {}

    async def connect_frontend(self, ws: WebSocket):
        await ws.accept()
        self.frontend_clients.append(ws)

    def disconnect_frontend(self, ws: WebSocket):
        if ws in self.frontend_clients:
            self.frontend_clients.remove(ws)

    async def connect_robot(self, robot_id: str, ws: WebSocket):
        await ws.accept()
        self.robot_connections[robot_id] = ws

    def disconnect_robot(self, robot_id: str):
        self.robot_connections.pop(robot_id, None)

    async def broadcast(self, message: dict):
        """Send message to all connected frontend clients."""
        dead: list[WebSocket] = []
        for client in self.frontend_clients:
            try:
                await client.send_json(message)
            except Exception:
                dead.append(client)
        for c in dead:
            self.disconnect_frontend(c)

    async def send_to_robot(self, robot_id: str, message: dict) -> bool:
        ws = self.robot_connections.get(robot_id)
        if not ws:
            return False
        try:
            await ws.send_json(message)
            return True
        except Exception:
            self.disconnect_robot(robot_id)
            return False


manager = ConnectionManager()

# ---------------------------------------------------------------------------
# Initial seed data — mirrors the frontend hardcoded store
# ---------------------------------------------------------------------------

_seed_robots: list[Robot] = [
    Robot(
        id='r-01', name='Alpha', model='GuardBot X200', status='patrol',
        battery=87, zone='Зона A', last_seen='2 хв тому',
        ip_address='192.168.1.101', serial_number='GBX-2024-001',
        position=Position(x=80, y=100),
        sensors=Sensors(camera=True, motion=True, thermal=False, audio=True),
        schedule=Schedule(start='08:00', end='20:00', days=[1, 2, 3, 4, 5]),
        patrol_type='perimeter', patrol_speed=60, sensitivity=75,
        auth_key='GBX2-A7F2-K9M3',
    ),
    Robot(
        id='r-02', name='Beta', model='GuardBot X200', status='charging',
        battery=23, zone='Зона A', last_seen='5 хв тому',
        ip_address='192.168.1.102', serial_number='GBX-2024-002',
        position=Position(x=240, y=100),
        sensors=Sensors(camera=True, motion=True, thermal=True, audio=False),
        schedule=Schedule(start='09:00', end='21:00', days=[1, 2, 3, 4, 5, 6]),
        patrol_type='zone', patrol_speed=50, sensitivity=80,
        auth_key='GBX2-B3D8-P2N6',
    ),
    Robot(
        id='r-03', name='Gamma', model='GuardBot X300', status='alert',
        battery=65, zone='Зона C', last_seen='1 хв тому',
        ip_address='192.168.1.103', serial_number='GBX-2024-003',
        position=Position(x=450, y=380),
        sensors=Sensors(camera=True, motion=True, thermal=True, audio=True),
        schedule=Schedule(start='00:00', end='23:59', days=[0, 1, 2, 3, 4, 5, 6]),
        patrol_type='perimeter', patrol_speed=70, sensitivity=90,
        auth_key='GBX3-C4H1-X5Q8',
    ),
    Robot(
        id='r-04', name='Delta', model='GuardBot X100', status='online',
        battery=94, zone='Зона B', last_seen='30 сек тому',
        ip_address='192.168.1.104', serial_number='GBX-2023-004',
        position=Position(x=260, y=390),
        sensors=Sensors(camera=True, motion=False, thermal=False, audio=False),
        schedule=Schedule(start='07:00', end='19:00', days=[1, 2, 3, 4, 5]),
        patrol_type='random', patrol_speed=40, sensitivity=60,
        auth_key='GBX1-D9J4-R7L2',
    ),
    Robot(
        id='r-05', name='Epsilon', model='GuardBot X300', status='patrol',
        battery=71, zone='Зона B', last_seen='1 хв тому',
        ip_address='192.168.1.105', serial_number='GBX-2024-005',
        position=Position(x=250, y=380),
        sensors=Sensors(camera=True, motion=True, thermal=False, audio=True),
        schedule=Schedule(start='06:00', end='18:00', days=[0, 1, 2, 3, 4, 5, 6]),
        patrol_type='zone', patrol_speed=65, sensitivity=85,
        auth_key='GBX3-E2M6-T8V5',
    ),
    Robot(
        id='r-06', name='Zeta', model='GuardBot X100', status='offline',
        battery=0, zone='Зона C', last_seen='2 год тому',
        ip_address='192.168.1.106', serial_number='GBX-2023-006',
        position=Position(x=640, y=390),
        sensors=Sensors(camera=False, motion=True, thermal=False, audio=False),
        schedule=Schedule(start='10:00', end='22:00', days=[6, 0]),
        patrol_type='random', patrol_speed=45, sensitivity=65,
        auth_key='GBX1-F5N9-Y3W1',
    ),
]

_seed_notifications: list[Notification] = [
    Notification(id='n-01', severity='alert', message='Виявлено рух у забороненій зоні', robot_name='Gamma', zone='Зона C', time='2 хв тому', read=False),
    Notification(id='n-02', severity='alert', message='Невідома особа в зоні спостереження', robot_name='Alpha', zone='Зона A', time='8 хв тому', read=False),
    Notification(id='n-03', severity='warning', message='Низький заряд батареї (23%)', robot_name='Beta', zone='Зона A', time='15 хв тому', read=True),
    Notification(id='n-04', severity='system', message='Робот Zeta відключився від мережі', robot_name='Zeta', zone='Зона C', time='2 год тому', read=True),
    Notification(id='n-05', severity='info', message='Патрулювання завершено, зону перевірено', robot_name='Delta', zone='Зона B', time='3 год тому', read=True),
    Notification(id='n-06', severity='warning', message='Перешкода на маршруті патрулювання', robot_name='Epsilon', zone='Зона B', time='4 год тому', read=True),
    Notification(id='n-07', severity='info', message='Налаштування патрулювання оновлено', robot_name='Alpha', zone='Зона A', time='5 год тому', read=True),
]

# Runtime in-memory stores (keyed by id for O(1) lookup)
robots: dict[str, Robot] = {r.id: r for r in _seed_robots}
notifications: dict[str, Notification] = {n.id: n for n in _seed_notifications}


def make_notification(severity, message, robot_name=None, zone=None) -> Notification:
    now = datetime.now().strftime('%H:%M')
    return Notification(
        id=f'n-{uuid.uuid4().hex[:8]}',
        severity=severity,
        message=message,
        robot_name=robot_name,
        zone=zone,
        time=now,
        read=False,
    )
