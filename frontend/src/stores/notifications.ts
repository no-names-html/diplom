import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { http } from '@/api/http'

export type Severity = 'alert' | 'warning' | 'info' | 'system'

export interface Notification {
  id: string
  severity: Severity
  message: string
  robotName?: string
  zone?: string
  time: string
  read: boolean
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function fromApi(n: any): Notification {
  return {
    id:        n.id,
    severity:  n.severity,
    message:   n.message,
    robotName: n.robot_name,
    zone:      n.zone,
    time:      n.time,
    read:      n.read,
  }
}

export const useNotificationsStore = defineStore('notifications', () => {
  const items = ref<Notification[]>([])

  const unreadCount = computed(() => items.value.filter(n => !n.read).length)

  async function fetchAll() {
    const data = await http.get<unknown[]>('/api/notifications')
    items.value = data.map(fromApi)
  }

  function addNotification(raw: unknown) {
    items.value.unshift(fromApi(raw))
  }

  function applyUpdate(raw: unknown) {
    const updated = fromApi(raw)
    const idx = items.value.findIndex(n => n.id === updated.id)
    if (idx >= 0) items.value[idx] = updated
  }

  function markAllAsRead() {
    items.value = items.value.map(n => ({ ...n, read: true }))
  }

  async function markRead(id: string) {
    await http.patch(`/api/notifications/${id}/read`, {})
    applyUpdate({ ...items.value.find(n => n.id === id)!, read: true })
  }

  async function markAllRead() {
    await http.patch('/api/notifications/read-all', {})
    markAllAsRead()
  }

  return { items, unreadCount, fetchAll, addNotification, applyUpdate, markAllAsRead, markRead, markAllRead }
})
