"""
GuardBot Robot Simulator
Simulates physical GuardBot robots connecting to the backend via WebSocket.
Each robot authenticates with its unique auth key (as printed on the robot label).
New robots registered in the UI are discovered automatically via backend polling.

Usage:
    python simulator.py
    python simulator.py --ws ws://192.168.1.X:8000 --http http://192.168.1.X:8000
"""

import asyncio
import json
import random
import argparse
import urllib.request
from datetime import datetime
from typing import Optional
import websockets

BACKEND_WS   = 'ws://localhost:8000'
BACKEND_HTTP = 'http://localhost:8000'

# Physical robot registry — simulates robots present on the local network.
# In a real system, each robot has these values hardcoded in its firmware.
# Indexed by IP address: the backend finds a robot by its registered IP.
ROBOT_REGISTRY: dict[str, dict] = {
    '192.168.1.101': {'auth_key': 'GBX2-A7F2-K9M3', 'zone': 'Зона A'},
    '192.168.1.102': {'auth_key': 'GBX2-B3D8-P2N6', 'zone': 'Зона A'},
    '192.168.1.103': {'auth_key': 'GBX3-C4H1-X5Q8', 'zone': 'Зона C'},
    '192.168.1.104': {'auth_key': 'GBX1-D9J4-R7L2', 'zone': 'Зона B'},
    '192.168.1.105': {'auth_key': 'GBX3-E2M6-T8V5', 'zone': 'Зона B'},
    '192.168.1.106': {'auth_key': 'GBX1-F5N9-Y3W1', 'zone': 'Зона C'},
    '192.168.1.107': {'auth_key': 'GBX3-G6K2-L4P9', 'zone': 'Зона A'},  # demo — register via UI
}

ZONE_BOUNDS = {
    'Зона A': {'x': (15,  355), 'y': (15,  195)},
    'Зона B': {'x': (165, 350), 'y': (285, 495)},
    'Зона C': {'x': (365, 785), 'y': (285, 495)},
}

TRANSIT_SPEED = 60

PATROL_MESSAGES = [
    'Виявлено рух у забороненій зоні',
    'Невідома особа в зоні спостереження',
    'Підозріла активність поблизу периметру',
    "Об'єкт перетнув межу зони",
]
WARNING_MESSAGES = [
    'Перешкода на маршруті патрулювання',
    'Збій сенсору руху',
    "Нестабільний сигнал зв'язку",
]

# Active robot tasks: robot_id → asyncio.Task
active_robots: dict[str, asyncio.Task] = {}


class RobotSimulator:
    def __init__(self, robot_id: str, auth_key: str, zone: str):
        self.id = robot_id
        self.auth_key = auth_key
        self.zone = zone if zone in ZONE_BOUNDS else 'Зона A'

        bounds = ZONE_BOUNDS[self.zone]
        self.x = float(random.randint(*bounds['x']))
        self.y = float(random.randint(*bounds['y']))
        self.battery = random.randint(30, 100)
        self.status = random.choice(['patrol', 'patrol', 'patrol', 'online', 'charging'])
        self.dx = random.uniform(-3, 3)
        self.dy = random.uniform(-3, 3)
        self.target_x: Optional[float] = None
        self.target_y: Optional[float] = None
        self.pending_zone: Optional[str] = None

    def _move(self):
        if self.target_x is not None:
            dx = self.target_x - self.x
            dy = self.target_y - self.y
            dist = (dx ** 2 + dy ** 2) ** 0.5
            if dist <= TRANSIT_SPEED:
                self.x, self.y = self.target_x, self.target_y
                self.target_x = self.target_y = None
                if self.pending_zone:
                    self.zone = self.pending_zone
                    self.pending_zone = None
                    self.dx = random.uniform(-3, 3)
                    self.dy = random.uniform(-3, 3)
            else:
                self.x += (dx / dist) * TRANSIT_SPEED
                self.y += (dy / dist) * TRANSIT_SPEED
            return

        bounds = ZONE_BOUNDS.get(self.zone, ZONE_BOUNDS['Зона A'])
        self.x = max(bounds['x'][0], min(bounds['x'][1], self.x + self.dx))
        self.y = max(bounds['y'][0], min(bounds['y'][1], self.y + self.dy))
        if self.x <= bounds['x'][0] or self.x >= bounds['x'][1]:
            self.dx *= -1
        if self.y <= bounds['y'][0] or self.y >= bounds['y'][1]:
            self.dy *= -1

    def _tick(self):
        if self.target_x is not None:
            self._move()
            self.battery = max(0, self.battery - random.uniform(0.05, 0.15))
            return
        if self.status == 'patrol':
            self._move()
            self.battery = max(0, self.battery - random.uniform(0.1, 0.3))
            if self.battery < 15:
                self.status = 'charging'
        elif self.status == 'charging':
            self.battery = min(100, self.battery + random.uniform(1, 2))
            if self.battery >= 95:
                self.status = 'patrol'
        elif self.status == 'online':
            if random.random() < 0.1:
                self.status = 'patrol'

    def telemetry(self) -> dict:
        return {
            'type': 'telemetry',
            'battery': round(self.battery),
            'status': self.status,
            'position': {'x': round(self.x, 1), 'y': round(self.y, 1)},
            'last_seen': datetime.now().strftime('%H:%M:%S'),
        }

    def maybe_alert(self) -> Optional[dict]:
        if self.status == 'patrol' and random.random() < 0.04:
            return {'type': 'alert', 'severity': 'alert', 'message': random.choice(PATROL_MESSAGES)}
        if random.random() < 0.02:
            return {'type': 'alert', 'severity': 'warning', 'message': random.choice(WARNING_MESSAGES)}
        return None


async def run_robot(robot_id: str, auth_key: str, zone: str, backend_ws: str):
    sim = RobotSimulator(robot_id, auth_key, zone)
    url = f'{backend_ws}/ws/robot/{robot_id}'
    label = robot_id

    while True:
        try:
            print(f'[{label}] Підключення до {url}...')
            async with websockets.connect(url) as ws:

                # ── Auth handshake ───────────────────────────────────────────
                await ws.send(json.dumps({'type': 'auth', 'auth_key': auth_key}))
                raw_ack = await ws.recv()
                ack = json.loads(raw_ack)

                if ack.get('type') == 'auth_error':
                    print(f'[{label}] Помилка автентифікації: {ack.get("message")}')
                    active_robots.pop(robot_id, None)
                    return

                label = ack.get('robot_name', robot_id)
                print(f'[{label}] Автентифіковано і підключено ✓')
                # ────────────────────────────────────────────────────────────

                async def listen():
                    async for raw in ws:
                        try:
                            msg = json.loads(raw)
                            if msg.get('type') != 'command':
                                continue
                            cmd = msg.get('command')
                            if cmd == 'start_patrol':
                                sim.status = 'patrol'
                            elif cmd == 'stop':
                                sim.status = 'online'
                            elif cmd == 'return_to_base':
                                sim.status = 'charging'
                            elif cmd == 'set_zone':
                                new_zone = msg.get('params', {}).get('zone')
                                if new_zone and new_zone in ZONE_BOUNDS:
                                    bounds = ZONE_BOUNDS[new_zone]
                                    sim.target_x = float(random.randint(*bounds['x']))
                                    sim.target_y = float(random.randint(*bounds['y']))
                                    sim.pending_zone = new_zone
                                    sim.status = 'patrol'
                                    print(f'[{label}] Рухається до зони {new_zone}')
                        except Exception:
                            pass

                async def send_loop():
                    while True:
                        sim._tick()
                        await ws.send(json.dumps(sim.telemetry()))
                        alert = sim.maybe_alert()
                        if alert:
                            print(f'[{label}] Алерт: {alert["message"]}')
                            await ws.send(json.dumps(alert))
                        await asyncio.sleep(2)

                await asyncio.gather(listen(), send_loop())

        except websockets.exceptions.ConnectionClosedError as e:
            if e.code == 4004:
                print(f'[{label}] Видалено з системи або відхилено')
                active_robots.pop(robot_id, None)
                return
            print(f'[{label}] З\'єднання втрачено ({e}), повтор через 5 сек...')
            await asyncio.sleep(5)
        except (ConnectionRefusedError, OSError) as e:
            print(f'[{label}] Бекенд недоступний ({e}), повтор через 5 сек...')
            await asyncio.sleep(5)


async def fetch_robots(http_url: str) -> list[dict]:
    """Fetch registered robots from backend (sync urllib in thread to stay async-clean)."""
    def _get():
        with urllib.request.urlopen(f'{http_url}/api/robots', timeout=5) as r:
            return json.loads(r.read().decode())
    return await asyncio.to_thread(_get)


async def discovery_loop(backend_ws: str, backend_http: str):
    """
    Polls the backend every 3 seconds.
    For each registered robot whose IP matches the local ROBOT_REGISTRY,
    starts a connection task if not already active.
    """
    print('Сканування мережі — пошук зареєстрованих роботів...\n')
    while True:
        try:
            robots = await fetch_robots(backend_http)
            for robot in robots:
                rid = robot['id']
                ip  = robot['ip_address']
                if ip in ROBOT_REGISTRY and rid not in active_robots:
                    entry = ROBOT_REGISTRY[ip]
                    print(f'Виявлено: {robot.get("name", rid)} @ {ip}  →  підключення...')
                    task = asyncio.create_task(
                        run_robot(rid, entry['auth_key'], entry['zone'], backend_ws)
                    )
                    active_robots[rid] = task
        except Exception as e:
            print(f'[Discovery] {e}')

        # Clean up finished tasks
        for rid in [r for r, t in active_robots.items() if t.done()]:
            active_robots.pop(rid, None)

        await asyncio.sleep(3)


async def main(backend_ws: str, backend_http: str):
    print(f'GuardBot Simulator')
    print(f'  WebSocket : {backend_ws}')
    print(f'  HTTP API  : {backend_http}')
    print(f'  Роботів у реєстрі: {len(ROBOT_REGISTRY)}\n')
    await discovery_loop(backend_ws, backend_http)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ws',   default=BACKEND_WS,   help='Backend WebSocket URL')
    parser.add_argument('--http', default=BACKEND_HTTP, help='Backend HTTP URL')
    args = parser.parse_args()
    asyncio.run(main(args.ws, args.http))
