import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Room {
  id: string
  label: string
  zone: 'a' | 'b' | 'c' | 'restricted' | null
  x: number
  y: number
  w: number
  h: number
}

const STORAGE_KEY = 'guardbot-map-v1'

const DEFAULT_ROOMS: Room[] = [
  { id: 'entrance', label: 'Вхідний хол',  zone: 'a',          x: 0,   y: 0,   w: 160, h: 500 },
  { id: 'office1',  label: 'Офіс 1',       zone: 'a',          x: 160, y: 0,   w: 200, h: 200 },
  { id: 'office2',  label: 'Офіс 2',       zone: 'b',          x: 360, y: 0,   w: 200, h: 200 },
  { id: 'server',   label: 'Серверна',      zone: 'restricted', x: 560, y: 0,   w: 240, h: 200 },
  { id: 'corridor', label: 'Коридор',       zone: null,         x: 160, y: 200, w: 640, h: 80  },
  { id: 'storage',  label: 'Склад',         zone: 'b',          x: 160, y: 280, w: 200, h: 220 },
  { id: 'meeting',  label: 'Переговорна',   zone: 'c',          x: 360, y: 280, w: 200, h: 220 },
  { id: 'security', label: 'Охорона',       zone: 'c',          x: 560, y: 280, w: 240, h: 220 },
]


export const ZONE_STYLE: Record<string, { fill: string; stroke: string; label: string; labelColor: string }> = {
  a:          { fill: 'rgba(59,130,246,0.15)',  stroke: 'rgba(59,130,246,0.5)',  label: 'Зона A',     labelColor: '#93c5fd' },
  b:          { fill: 'rgba(16,185,129,0.15)',  stroke: 'rgba(16,185,129,0.5)',  label: 'Зона B',     labelColor: '#6ee7b7' },
  c:          { fill: 'rgba(245,158,11,0.15)',  stroke: 'rgba(245,158,11,0.5)',  label: 'Зона C',     labelColor: '#fcd34d' },
  restricted: { fill: 'rgba(239,68,68,0.18)',   stroke: 'rgba(239,68,68,0.5)',   label: 'Заборонена', labelColor: '#fca5a5' },
  none:       { fill: 'rgba(30,41,59,0.5)',     stroke: 'rgba(71,85,105,0.6)',   label: '',           labelColor: '' },
}

export const useMapStore = defineStore('map', () => {
  function loadSaved() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (raw) return JSON.parse(raw) as { rooms: Room[]; waypoints: Waypoint[] }
    } catch { /* ignore */ }
    return null
  }

  const saved = loadSaved()
  const rooms = ref<Room[]>(saved?.rooms ?? DEFAULT_ROOMS.map(r => ({ ...r })))

  function save() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ rooms: rooms.value }))
  }

  function addRoom(r: Room)       { rooms.value.push(r); save() }
  function deleteRoom(id: string) { rooms.value = rooms.value.filter(r => r.id !== id); save() }

  function updateRoom(id: string, changes: Partial<Room>, silent = false) {
    const i = rooms.value.findIndex(r => r.id === id)
    if (i < 0) return
    rooms.value[i] = { ...rooms.value[i], ...changes }
    if (!silent) save()
  }

  function reset() {
    rooms.value = DEFAULT_ROOMS.map(r => ({ ...r }))
    save()
  }

  return { rooms, save, addRoom, updateRoom, deleteRoom, reset }
})
