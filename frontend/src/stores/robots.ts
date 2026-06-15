import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { http } from '@/api/http'

export type RobotStatus = 'patrol' | 'alert' | 'charging' | 'online' | 'offline'

export interface Robot {
  id: string
  name: string
  model: string
  status: RobotStatus
  battery: number
  zone: string
  lastSeen: string
  ipAddress: string
  serialNumber: string
  position: { x: number; y: number }
  sensors: { camera: boolean; motion: boolean; thermal: boolean; audio: boolean }
  schedule: { start: string; end: string; days: number[] }
  patrolType: 'perimeter' | 'zone' | 'random'
  patrolSpeed: number
  sensitivity: number
  connected: boolean
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function fromApi(r: any): Robot {
  return {
    id:           r.id,
    name:         r.name,
    model:        r.model,
    status:       r.status,
    battery:      r.battery,
    zone:         r.zone,
    lastSeen:     r.last_seen,
    ipAddress:    r.ip_address,
    serialNumber: r.serial_number,
    position:     r.position,
    sensors:      r.sensors,
    schedule:     r.schedule,
    patrolType:   r.patrol_type,
    patrolSpeed:  r.patrol_speed,
    sensitivity:  r.sensitivity,
    connected:    r.connected ?? false,
  }
}

export const useRobotsStore = defineStore('robots', () => {
  const robots = ref<Robot[]>([])

  const onlineCount = computed(() => robots.value.filter(r => r.status !== 'offline').length)
  const patrolCount = computed(() => robots.value.filter(r => r.status === 'patrol').length)
  const alertCount  = computed(() => robots.value.filter(r => r.status === 'alert').length)

  async function fetchAll() {
    const data = await http.get<unknown[]>('/api/robots')
    robots.value = data.map(fromApi)
  }

  function applyUpdate(raw: unknown) {
    const updated = fromApi(raw)
    const idx = robots.value.findIndex(r => r.id === updated.id)
    if (idx >= 0) robots.value[idx] = updated
    else robots.value.push(updated)
  }

  async function saveSettings(robotId: string, settings: Partial<Robot>) {
    const body: Record<string, unknown> = {}
    if (settings.name        !== undefined) body.name         = settings.name
    if (settings.zone        !== undefined) body.zone         = settings.zone
    if (settings.patrolType  !== undefined) body.patrol_type  = settings.patrolType
    if (settings.patrolSpeed !== undefined) body.patrol_speed = settings.patrolSpeed
    if (settings.sensitivity !== undefined) body.sensitivity  = settings.sensitivity
    if (settings.sensors     !== undefined) body.sensors      = settings.sensors
    if (settings.schedule    !== undefined) body.schedule     = settings.schedule

    const data = await http.patch<unknown>(`/api/robots/${robotId}`, body)
    applyUpdate(data)
  }

  async function sendCommand(robotId: string, command: string, params: object = {}) {
    await http.post(`/api/robots/${robotId}/command`, { type: 'command', command, params })
  }

  async function addRobot(name: string, ipAddress: string, model = 'GuardBot X200', authKey = '') {
    const data = await http.post<unknown>('/api/robots', { name, ip_address: ipAddress, model, auth_key: authKey })
    applyUpdate(data)
  }

  async function removeRobot(robotId: string) {
    await http.delete(`/api/robots/${robotId}`)
    removeFromStore(robotId)
  }

  function removeFromStore(robotId: string) {
    const idx = robots.value.findIndex(r => r.id === robotId)
    if (idx >= 0) robots.value.splice(idx, 1)
  }

  return { robots, onlineCount, patrolCount, alertCount, fetchAll, applyUpdate, saveSettings, sendCommand, addRobot, removeRobot, removeFromStore }
})
