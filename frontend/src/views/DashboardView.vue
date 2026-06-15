<script setup lang="ts">
import { Bot, Activity, AlertTriangle, Zap, ChevronRight, TrendingUp } from '@lucide/vue'
import { useRobotsStore } from '@/stores/robots'
import { useNotificationsStore } from '@/stores/notifications'

const robotsStore = useRobotsStore()
const notifStore = useNotificationsStore()

const statusColor: Record<string, string> = {
  patrol:   'bg-blue-500/10 text-blue-400 border-blue-500/30',
  alert:    'bg-red-500/10 text-red-400 border-red-500/30',
  charging: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
  online:   'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  offline:  'bg-slate-500/10 text-slate-400 border-slate-500/30',
}
const statusLabel: Record<string, string> = {
  patrol: 'Патрулює', alert: 'Тривога', charging: 'Заряджається', online: 'Онлайн', offline: 'Офлайн',
}
const severityColor: Record<string, string> = {
  alert:   'bg-red-500',
  warning: 'bg-amber-500',
  info:    'bg-blue-500',
  system:  'bg-slate-500',
}

const zones = [
  { name: 'Зона A', robots: 2, coverage: 100, color: 'bg-blue-500' },
  { name: 'Зона B', robots: 2, coverage: 80, color: 'bg-emerald-500' },
  { name: 'Зона C', robots: 2, coverage: 55, color: 'bg-amber-500' },
]
</script>

<template>
  <div class="space-y-6">
    <!-- Page title -->
    <div>
      <h1 class="text-xl font-semibold text-white">Дашборд</h1>
      <p class="text-sm text-slate-400">Загальний стан системи охорони</p>
    </div>

    <!-- Stats -->
    <div class="grid grid-cols-4 gap-4">
      <div class="rounded-xl border border-slate-700/50 bg-slate-800/40 p-4">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs text-slate-400">Всього роботів</p>
            <p class="mt-1 text-2xl font-bold text-white">{{ robotsStore.robots.length }}</p>
          </div>
          <div class="rounded-lg bg-slate-700/50 p-2">
            <Bot class="h-5 w-5 text-slate-300" />
          </div>
        </div>
        <p class="mt-3 text-xs text-slate-500">Зареєстровано в системі</p>
      </div>

      <div class="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs text-emerald-400">Активні</p>
            <p class="mt-1 text-2xl font-bold text-white">{{ robotsStore.onlineCount }}</p>
          </div>
          <div class="rounded-lg bg-emerald-500/20 p-2">
            <Activity class="h-5 w-5 text-emerald-400" />
          </div>
        </div>
        <p class="mt-3 flex items-center gap-1 text-xs text-emerald-500">
          <TrendingUp class="h-3 w-3" />
          {{ Math.round((robotsStore.onlineCount / robotsStore.robots.length) * 100) }}% від загальної кількості
        </p>
      </div>

      <div class="rounded-xl border border-blue-500/20 bg-blue-500/5 p-4">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs text-blue-400">Патрулюють</p>
            <p class="mt-1 text-2xl font-bold text-white">{{ robotsStore.patrolCount }}</p>
          </div>
          <div class="rounded-lg bg-blue-500/20 p-2">
            <Bot class="h-5 w-5 text-blue-400" />
          </div>
        </div>
        <p class="mt-3 text-xs text-blue-500">Зараз на маршруті</p>
      </div>

      <div class="rounded-xl border border-red-500/20 bg-red-500/5 p-4">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs text-red-400">Тривоги</p>
            <p class="mt-1 text-2xl font-bold text-white">{{ robotsStore.alertCount }}</p>
          </div>
          <div class="rounded-lg bg-red-500/20 p-2">
            <AlertTriangle class="h-5 w-5 text-red-400" />
          </div>
        </div>
        <p class="mt-3 text-xs text-red-500">Потребують уваги</p>
      </div>
    </div>

    <!-- Main content -->
    <div class="grid grid-cols-3 gap-4">
      <!-- Robot list -->
      <div class="col-span-2 rounded-xl border border-slate-700/50 bg-slate-800/40">
        <div class="flex items-center justify-between border-b border-slate-700/50 px-5 py-3.5">
          <h2 class="text-sm font-semibold text-white">Стан роботів</h2>
          <RouterLink to="/robots" class="flex items-center gap-1 text-xs text-blue-400 hover:text-blue-300">
            Всі роботи <ChevronRight class="h-3 w-3" />
          </RouterLink>
        </div>
        <div class="divide-y divide-slate-700/30">
          <div
            v-for="robot in robotsStore.robots"
            :key="robot.id"
            class="flex items-center gap-4 px-5 py-3.5 hover:bg-slate-700/20 transition-colors"
          >
            <!-- Avatar -->
            <div class="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-700">
              <Bot class="h-4.5 w-4.5 text-slate-300" />
            </div>
            <!-- Info -->
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2">
                <span class="text-sm font-medium text-white">{{ robot.name }}</span>
                <span class="text-xs text-slate-500">{{ robot.model }}</span>
              </div>
              <p class="text-xs text-slate-500">{{ robot.zone }} · {{ robot.lastSeen }}</p>
            </div>
            <!-- Status -->
            <span :class="['rounded-md border px-2 py-0.5 text-xs font-medium', statusColor[robot.status]]">
              {{ statusLabel[robot.status] }}
            </span>
            <!-- Battery -->
            <div class="flex items-center gap-1.5 w-20">
              <Zap class="h-3.5 w-3.5 text-slate-400 flex-shrink-0" />
              <div class="flex-1 h-1.5 rounded-full bg-slate-700">
                <div
                  class="h-1.5 rounded-full transition-all"
                  :class="robot.battery > 50 ? 'bg-emerald-500' : robot.battery > 20 ? 'bg-amber-500' : 'bg-red-500'"
                  :style="{ width: `${robot.battery}%` }"
                />
              </div>
              <span class="text-xs text-slate-400 w-6 text-right">{{ robot.battery }}%</span>
            </div>
            <!-- Settings link -->
            <RouterLink :to="`/robots/${robot.id}/settings`" class="text-slate-600 hover:text-slate-300 transition-colors">
              <ChevronRight class="h-4 w-4" />
            </RouterLink>
          </div>
        </div>
      </div>

      <!-- Right column -->
      <div class="space-y-4">
        <!-- Zone coverage -->
        <div class="rounded-xl border border-slate-700/50 bg-slate-800/40">
          <div class="border-b border-slate-700/50 px-5 py-3.5">
            <h2 class="text-sm font-semibold text-white">Покриття зон</h2>
          </div>
          <div class="space-y-4 px-5 py-4">
            <div v-for="zone in zones" :key="zone.name">
              <div class="mb-1.5 flex items-center justify-between">
                <div class="flex items-center gap-2">
                  <span class="h-2 w-2 rounded-full" :class="zone.color" />
                  <span class="text-sm text-slate-300">{{ zone.name }}</span>
                </div>
                <div class="flex items-center gap-2">
                  <span class="text-xs text-slate-500">{{ zone.robots }} робота</span>
                  <span class="text-xs font-semibold text-white">{{ zone.coverage }}%</span>
                </div>
              </div>
              <div class="h-1.5 rounded-full bg-slate-700">
                <div class="h-1.5 rounded-full transition-all" :class="zone.color" :style="{ width: `${zone.coverage}%` }" />
              </div>
            </div>
          </div>
        </div>

        <!-- Recent notifications -->
        <div class="rounded-xl border border-slate-700/50 bg-slate-800/40">
          <div class="flex items-center justify-between border-b border-slate-700/50 px-5 py-3.5">
            <h2 class="text-sm font-semibold text-white">Останні сповіщення</h2>
            <RouterLink to="/monitoring" class="flex items-center gap-1 text-xs text-blue-400 hover:text-blue-300">
              Всі <ChevronRight class="h-3 w-3" />
            </RouterLink>
          </div>
          <div class="divide-y divide-slate-700/30">
            <div
              v-for="notif in notifStore.items.slice(0, 4)"
              :key="notif.id"
              class="flex items-start gap-3 px-5 py-3"
            >
              <span class="mt-1.5 h-2 w-2 flex-shrink-0 rounded-full" :class="severityColor[notif.severity]" />
              <div class="flex-1 min-w-0">
                <p class="text-xs text-slate-300 leading-snug">{{ notif.message }}</p>
                <p class="mt-0.5 text-xs text-slate-500">{{ notif.robotName }} · {{ notif.time }}</p>
              </div>
              <span v-if="!notif.read" class="mt-1 h-1.5 w-1.5 flex-shrink-0 rounded-full bg-blue-500" />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
