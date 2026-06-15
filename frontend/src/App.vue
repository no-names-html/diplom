<script setup lang="ts">
import { onMounted } from 'vue'
import { socket } from '@/api/socket'
import { useRobotsStore } from '@/stores/robots'
import { useNotificationsStore } from '@/stores/notifications'

const robotsStore = useRobotsStore()
const notifStore  = useNotificationsStore()

// WebSocket message handlers
socket.on('init', (msg) => {
  const { robots, notifications } = msg as { robots: unknown[]; notifications: unknown[] }
  robots.forEach(r => robotsStore.applyUpdate(r))
  notifications.forEach(n => notifStore.applyUpdate(n))
})

socket.on('robot_update',        (msg) => robotsStore.applyUpdate(msg.robot))
socket.on('robot_removed',       (msg) => robotsStore.removeFromStore(msg.robot_id as string))
socket.on('new_notification',    (msg) => notifStore.addNotification(msg.notification))
socket.on('notification_update', (msg) => notifStore.applyUpdate(msg.notification))
socket.on('notifications_read_all', () => notifStore.markAllAsRead())

onMounted(async () => {
  // Connect WebSocket (will auto-reconnect on disconnect)
  socket.connect()

  // Fetch initial data via REST as fallback (WebSocket 'init' will overwrite on connect)
  await Promise.allSettled([
    robotsStore.fetchAll(),
    notifStore.fetchAll(),
  ])
})
</script>

<template>
  <RouterView />
</template>
