import json
import uuid as uuid_lib
import asyncio
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from models import Robot, RobotSettingsUpdate, Notification, RobotCommand, Position, Sensors, Schedule, RobotCreate
from state import manager, robots, notifications, make_notification

app = FastAPI(title='GuardBot API')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


# ---------------------------------------------------------------------------
# REST — Robots
# ---------------------------------------------------------------------------

@app.get('/api/robots', response_model=list[Robot])
def get_robots():
    return list(robots.values())


@app.get('/api/robots/{robot_id}', response_model=Robot)
def get_robot(robot_id: str):
    robot = robots.get(robot_id)
    if not robot:
        raise HTTPException(status_code=404, detail='Robot not found')
    return robot


@app.post('/api/robots', response_model=Robot, status_code=201)
async def create_robot(data: RobotCreate):
    robot_id = f'r-{uuid_lib.uuid4().hex[:6]}'
    robot = Robot(
        id=robot_id,
        name=data.name,
        model=data.model,
        status='offline',
        battery=100,
        zone='',
        last_seen='—',
        ip_address=data.ip_address,
        serial_number=f'GBX-{datetime.now().year}-{robot_id}',
        position=Position(x=0, y=0),
        sensors=Sensors(camera=True, motion=True, thermal=False, audio=False),
        schedule=Schedule(start='08:00', end='20:00', days=[1, 2, 3, 4, 5]),
        patrol_type='perimeter',
        patrol_speed=50,
        sensitivity=70,
        connected=False,
        auth_key=data.auth_key,
    )
    robots[robot_id] = robot
    await manager.broadcast({'type': 'robot_update', 'robot': robot.model_dump()})
    return robot


@app.delete('/api/robots/{robot_id}')
async def delete_robot(robot_id: str):
    robot = robots.get(robot_id)
    if not robot:
        raise HTTPException(status_code=404, detail='Robot not found')

    await manager.send_to_robot(robot_id, {
        'type': 'command', 'command': 'return_to_base', 'params': {},
    })

    await asyncio.sleep(1.5)

    ws = manager.robot_connections.get(robot_id)
    if ws:
        try:
            await ws.close(code=4004, reason='Robot removed from system')
        except Exception:
            pass

    robots.pop(robot_id, None)
    manager.disconnect_robot(robot_id)
    await manager.broadcast({'type': 'robot_removed', 'robot_id': robot_id})
    return {'status': 'deleted'}


@app.patch('/api/robots/{robot_id}', response_model=Robot)
async def update_robot_settings(robot_id: str, update: RobotSettingsUpdate):
    robot = robots.get(robot_id)
    if not robot:
        raise HTTPException(status_code=404, detail='Robot not found')

    data = update.model_dump(exclude_none=True)
    updated = robot.model_copy(update=data)
    robots[robot_id] = updated

    if 'zone' in data:
        await manager.send_to_robot(robot_id, {
            'type': 'command',
            'command': 'set_zone',
            'params': {'zone': data['zone']},
        })

    await manager.broadcast({'type': 'robot_update', 'robot': updated.model_dump()})
    return updated


@app.post('/api/robots/{robot_id}/command')
async def send_command(robot_id: str, cmd: RobotCommand):
    if robot_id not in robots:
        raise HTTPException(status_code=404, detail='Robot not found')

    sent = await manager.send_to_robot(robot_id, cmd.model_dump())
    if not sent:
        raise HTTPException(status_code=503, detail='Robot is not connected')
    return {'status': 'sent'}


# ---------------------------------------------------------------------------
# REST — Notifications
# ---------------------------------------------------------------------------

@app.get('/api/notifications', response_model=list[Notification])
def get_notifications():
    return sorted(notifications.values(), key=lambda n: n.id, reverse=True)


@app.patch('/api/notifications/{notif_id}/read')
async def mark_read(notif_id: str):
    notif = notifications.get(notif_id)
    if not notif:
        raise HTTPException(status_code=404, detail='Notification not found')

    notifications[notif_id] = notif.model_copy(update={'read': True})
    await manager.broadcast({'type': 'notification_update', 'notification': notifications[notif_id].model_dump()})
    return {'status': 'ok'}


@app.patch('/api/notifications/read-all')
async def mark_all_read():
    for nid, notif in notifications.items():
        notifications[nid] = notif.model_copy(update={'read': True})
    await manager.broadcast({'type': 'notifications_read_all'})
    return {'status': 'ok'}


# ---------------------------------------------------------------------------
# WebSocket — Frontend
# ---------------------------------------------------------------------------

@app.websocket('/ws/frontend')
async def ws_frontend(ws: WebSocket):
    await manager.connect_frontend(ws)
    try:
        # Send full current state on connect
        await ws.send_json({
            'type': 'init',
            'robots': [r.model_dump() for r in robots.values()],
            'notifications': [n.model_dump() for n in notifications.values()],
        })
        # Keep connection alive; frontend can send pings
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_frontend(ws)


# ---------------------------------------------------------------------------
# WebSocket — Robots
# ---------------------------------------------------------------------------

@app.websocket('/ws/robot/{robot_id}')
async def ws_robot(ws: WebSocket, robot_id: str):
    if robot_id not in robots:
        await ws.close(code=4004, reason='Unknown robot')
        return

    await ws.accept()

    # ── Auth handshake ───────────────────────────────────────────────────────
    try:
        raw_auth = await asyncio.wait_for(ws.receive_text(), timeout=10.0)
        auth_msg = json.loads(raw_auth)
    except (asyncio.TimeoutError, json.JSONDecodeError):
        await ws.close(code=4001, reason='Auth timeout')
        return

    if auth_msg.get('type') != 'auth' or auth_msg.get('auth_key') != robots[robot_id].auth_key:
        await ws.send_json({'type': 'auth_error', 'message': 'Невірний ключ автентифікації'})
        await ws.close(code=4001, reason='Invalid auth key')
        return

    await ws.send_json({'type': 'auth_ok', 'robot_name': robots[robot_id].name})
    # ────────────────────────────────────────────────────────────────────────

    manager.robot_connections[robot_id] = ws
    robots[robot_id] = robots[robot_id].model_copy(update={'connected': True})
    await manager.broadcast({'type': 'robot_update', 'robot': robots[robot_id].model_dump()})

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            msg_type = msg.get('type')

            if msg_type == 'telemetry':
                pos_raw = msg.get('position')
                position = Position(**pos_raw) if isinstance(pos_raw, dict) else robots[robot_id].position
                update = {
                    'battery': msg.get('battery', robots[robot_id].battery),
                    'status':   msg.get('status',  robots[robot_id].status),
                    'position': position,
                    'last_seen': msg.get('last_seen', 'щойно'),
                }
                robots[robot_id] = robots[robot_id].model_copy(update=update)
                await manager.broadcast({'type': 'robot_update', 'robot': robots[robot_id].model_dump()})

            elif msg_type == 'alert':
                notif = make_notification(
                    severity=msg.get('severity', 'alert'),
                    message=msg.get('message', 'Подія від робота'),
                    robot_name=robots[robot_id].name,
                    zone=robots[robot_id].zone,
                )
                notifications[notif.id] = notif
                await manager.broadcast({'type': 'new_notification', 'notification': notif.model_dump()})

    except WebSocketDisconnect:
        manager.disconnect_robot(robot_id)
        if robot_id in robots:
            robots[robot_id] = robots[robot_id].model_copy(update={'connected': False, 'status': 'offline'})
            await manager.broadcast({'type': 'robot_update', 'robot': robots[robot_id].model_dump()})
            notif = make_notification(
                severity='system',
                message=f'Робот {robots[robot_id].name} відключився від мережі',
                robot_name=robots[robot_id].name,
                zone=robots[robot_id].zone,
            )
            notifications[notif.id] = notif
            await manager.broadcast({'type': 'new_notification', 'notification': notif.model_dump()})


# ---------------------------------------------------------------------------

if __name__ == '__main__':
    import uvicorn
    uvicorn.run('main:app', host='0.0.0.0', port=8000, reload=True)
