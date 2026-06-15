<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Bell, Search } from '@lucide/vue'
import { useNotificationsStore } from '@/stores/notifications'

const route = useRoute()
const notifStore = useNotificationsStore()

const breadcrumb = computed(() => {
  const map: Record<string, string> = {
    dashboard: 'Дашборд',
    robots: 'Роботи',
    'robot-settings': 'Налаштування робота',
    map: 'Карта приміщення',
    distribution: 'Розподіл роботи',
    monitoring: 'Моніторинг',
  }
  return map[String(route.name)] ?? ''
})
</script>

<template>
  <header class="flex h-14 flex-shrink-0 items-center justify-between border-b border-slate-700/50 bg-slate-900/50 px-6">
    <div class="flex items-center gap-2 text-sm">
      <span class="text-slate-500">GuardBot</span>
      <span class="text-slate-600">/</span>
      <span class="font-medium text-slate-200">{{ breadcrumb }}</span>
    </div>

    <div class="flex items-center gap-3">
      <!-- Search -->
      <div class="flex items-center gap-2 rounded-lg bg-slate-800 px-3 py-1.5 text-slate-400">
        <Search class="h-3.5 w-3.5" />
        <input
          type="text"
          placeholder="Пошук..."
          class="w-36 bg-transparent text-xs text-slate-300 placeholder-slate-500 outline-none"
        />
      </div>

      <!-- Notifications -->
      <RouterLink to="/monitoring" class="relative flex h-8 w-8 items-center justify-center rounded-lg bg-slate-800 text-slate-400 hover:text-white transition-colors">
        <Bell class="h-4 w-4" />
        <span
          v-if="notifStore.unreadCount > 0"
          class="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-xs font-bold text-white"
        >
          {{ notifStore.unreadCount }}
        </span>
      </RouterLink>

      <!-- Status indicator -->
      <div class="flex items-center gap-2 rounded-lg bg-emerald-500/10 px-3 py-1.5">
        <span class="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
        <span class="text-xs font-medium text-emerald-400">Система активна</span>
      </div>
    </div>
  </header>
</template>
