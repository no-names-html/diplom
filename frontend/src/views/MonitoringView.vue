<script setup lang="ts">
import { ref, computed } from 'vue'
import { AlertTriangle, Info, Settings2, Bell, BellOff, Bot } from '@lucide/vue'
import { useRobotsStore } from '@/stores/robots'
import { useNotificationsStore } from '@/stores/notifications'
import { useMapStore, ZONE_STYLE } from '@/stores/map'
import type { Severity } from '@/stores/notifications'

const robotsStore = useRobotsStore()
const notifStore  = useNotificationsStore()
const mapStore    = useMapStore()

const mapViewBox = computed(() => {
  const rooms = mapStore.rooms
  if (!rooms.length) return '0 0 800 500'
  const pad  = 40
  const minX = Math.min(...rooms.map(r => r.x)) - pad
  const minY = Math.min(...rooms.map(r => r.y)) - pad
  const maxX = Math.max(...rooms.map(r => r.x + r.w)) + pad
  const maxY = Math.max(...rooms.map(r => r.y + r.h)) + pad
  return `${minX} ${minY} ${maxX - minX} ${maxY - minY}`
})

const activeFilter = ref<Severity | 'all'>('all')
const selectedRobotId = ref<string | null>(null)

const filters: { value: Severity | 'all'; label: string }[] = [
  { value: 'all', label: 'Всі' },
  { value: 'alert', label: 'Тривоги' },
  { value: 'warning', label: 'Попередження' },
  { value: 'info', label: 'Інфо' },
  { value: 'system', label: 'Система' },
]

const filteredNotifs = computed(() =>
  notifStore.items.filter(n => activeFilter.value === 'all' || n.severity === activeFilter.value)
)

const severityIcon: Record<string, typeof AlertTriangle> = {
  alert: AlertTriangle,
  warning: AlertTriangle,
  info: Info,
  system: Settings2,
}
const severityColor: Record<string, string> = {
  alert:   'text-red-400 bg-red-500/10 border-red-500/20',
  warning: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
  info:    'text-blue-400 bg-blue-500/10 border-blue-500/20',
  system:  'text-slate-400 bg-slate-500/10 border-slate-500/20',
}
const severityDot: Record<string, string> = {
  alert: 'bg-red-500', warning: 'bg-amber-500', info: 'bg-blue-500', system: 'bg-slate-500',
}

function selectRobot(id: string) {
  selectedRobotId.value = selectedRobotId.value === id ? null : id
}

const robotStatusConfig: Record<string, { stroke: string; fill: string; pulse: boolean }> = {
  patrol:   { stroke: 'rgb(59,130,246)',  fill: 'rgba(59,130,246,0.35)',  pulse: true },
  alert:    { stroke: 'rgb(239,68,68)',   fill: 'rgba(239,68,68,0.35)',   pulse: true },
  charging: { stroke: 'rgb(245,158,11)',  fill: 'rgba(245,158,11,0.25)',  pulse: false },
  online:   { stroke: 'rgb(16,185,129)', fill: 'rgba(16,185,129,0.25)', pulse: false },
  offline:  { stroke: 'rgb(100,116,139)', fill: 'rgba(100,116,139,0.2)', pulse: false },
}

const statusLabel: Record<string, string> = {
  patrol: 'Патрулює', alert: 'ТРИВОГА', charging: 'Заряджається', online: 'Онлайн', offline: 'Офлайн',
}
</script>

<template>
  <div class="flex flex-col gap-4" style="height: calc(100vh - 88px);">
    <!-- Header -->
    <div class="flex items-center justify-between flex-shrink-0">
      <div>
        <h1 class="text-xl font-semibold text-white">Моніторинг</h1>
        <p class="text-sm text-slate-400">Стан роботів у реальному часі та сповіщення</p>
      </div>
      <div class="flex items-center gap-3">
        <div class="flex items-center gap-2 rounded-lg bg-red-500/10 border border-red-500/20 px-3 py-1.5">
          <span class="h-2 w-2 rounded-full bg-red-500 animate-pulse" />
          <span class="text-xs font-medium text-red-400">{{ robotsStore.alertCount }} активних тривог</span>
        </div>
        <div class="flex items-center gap-2 rounded-lg bg-slate-800 px-3 py-1.5">
          <span class="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
          <span class="text-xs text-slate-300">Live</span>
        </div>
      </div>
    </div>

    <!-- Main layout -->
    <div class="flex flex-1 gap-4 overflow-hidden min-h-0">
      <!-- Map panel (left) -->
      <div class="flex flex-1 flex-col rounded-xl border border-slate-700/50 bg-slate-900/50 overflow-hidden">
        <div class="flex items-center justify-between border-b border-slate-700/50 px-4 py-3 flex-shrink-0">
          <p class="text-sm font-medium text-white">Розташування роботів</p>
          <div class="flex items-center gap-4 text-xs text-slate-400">
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-blue-500" /> Патрулює</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-red-500 animate-pulse" /> Тривога</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-amber-500" /> Заряджається</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-emerald-500" /> Онлайн</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-slate-500" /> Офлайн</span>
          </div>
        </div>

        <div class="flex-1 p-4 overflow-hidden">
          <svg :viewBox="mapViewBox" class="w-full h-full">
            <defs>
              <pattern id="gridm" width="20" height="20" patternUnits="userSpaceOnUse">
                <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(71,85,105,0.15)" stroke-width="0.5"/>
              </pattern>
            </defs>
            <rect width="800" height="500" fill="url(#gridm)" />

            <!-- Floor plan (from map editor) -->
            <g v-for="room in mapStore.rooms" :key="room.id">
              <rect
                :x="room.x" :y="room.y" :width="room.w" :height="room.h"
                :fill="ZONE_STYLE[room.zone ?? 'none'].fill"
                :stroke="ZONE_STYLE[room.zone ?? 'none'].stroke"
                stroke-width="1.5"
              />
              <text
                :x="room.x + room.w / 2"
                :y="room.y + room.h / 2"
                text-anchor="middle"
                :fill="room.zone === 'restricted' ? 'rgba(252,165,165,0.7)' : 'rgba(100,116,139,0.8)'"
                font-size="10"
                font-family="system-ui"
              >{{ room.label }}{{ room.zone === 'restricted' ? ' 🔒' : '' }}</text>
            </g>

            <!-- Robot dots -->
            <g
              v-for="robot in robotsStore.robots"
              :key="robot.id"
              class="cursor-pointer"
              @click="selectRobot(robot.id)"
            >
              <!-- Selected highlight ring -->
              <circle
                v-if="selectedRobotId === robot.id"
                :cx="robot.position.x" :cy="robot.position.y" r="22"
                fill="none" stroke="rgba(255,255,255,0.2)" stroke-width="1" stroke-dasharray="4,3"
                class="robot-pos"
              />
              <!-- Pulse ring -->
              <circle
                v-if="robot.status === 'patrol' || robot.status === 'alert'"
                :cx="robot.position.x" :cy="robot.position.y" r="14"
                :fill="robotStatusConfig[robot.status].fill"
                :stroke="robotStatusConfig[robot.status].stroke"
                stroke-width="1"
                :class="['robot-pos', robot.status === 'alert' ? 'pulse-ring' : 'pulse-ring-slow']"
              />
              <!-- Main dot -->
              <circle
                :cx="robot.position.x" :cy="robot.position.y" r="13"
                :fill="robotStatusConfig[robot.status].fill"
                :stroke="selectedRobotId === robot.id ? '#ffffff' : robotStatusConfig[robot.status].stroke"
                :stroke-width="selectedRobotId === robot.id ? 2.5 : 1.5"
                class="robot-pos"
              />
              <!-- Initial -->
              <text
                :x="robot.position.x" :y="robot.position.y + 4"
                text-anchor="middle" fill="white" font-size="10" font-family="system-ui" font-weight="700"
                class="robot-text"
              >{{ robot.name[0] }}</text>
              <!-- Name label -->
              <text
                :x="robot.position.x" :y="robot.position.y - 18"
                text-anchor="middle" fill="rgba(226,232,240,0.95)" font-size="9" font-family="system-ui" font-weight="600"
                class="robot-text"
              >{{ robot.name }}</text>
            </g>
          </svg>
        </div>

        <!-- Robot detail bar (shown when selected) -->
        <div v-if="selectedRobotId" class="border-t border-slate-700/50 flex-shrink-0">
          <div
            v-for="robot in robotsStore.robots.filter(r => r.id === selectedRobotId)"
            :key="robot.id"
            class="flex items-center gap-6 px-5 py-3"
          >
            <div class="flex items-center gap-3">
              <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-700">
                <Bot class="h-4 w-4 text-slate-300" />
              </div>
              <div>
                <p class="text-sm font-semibold text-white">{{ robot.name }}</p>
                <p class="text-xs text-slate-400">{{ robot.model }}</p>
              </div>
            </div>
            <div class="text-xs text-slate-400">
              <span class="text-slate-500">Статус:</span>
              <span class="ml-1" :class="robot.status === 'alert' ? 'text-red-400 font-semibold' : 'text-slate-200'">
                {{ statusLabel[robot.status] }}
              </span>
            </div>
            <div class="text-xs text-slate-400">
              <span class="text-slate-500">Зона:</span>
              <span class="ml-1 text-slate-200">{{ robot.zone }}</span>
            </div>
            <div class="text-xs text-slate-400">
              <span class="text-slate-500">Батарея:</span>
              <span class="ml-1" :class="robot.battery > 50 ? 'text-emerald-400' : robot.battery > 20 ? 'text-amber-400' : 'text-red-400'">
                {{ robot.battery }}%
              </span>
            </div>
            <div class="text-xs text-slate-400">
              <span class="text-slate-500">IP:</span>
              <span class="ml-1 font-mono text-slate-200">{{ robot.ipAddress }}</span>
            </div>
            <RouterLink :to="`/robots/${robot.id}/settings`" class="ml-auto text-xs text-blue-400 hover:underline">
              Налаштування →
            </RouterLink>
          </div>
        </div>
      </div>

      <!-- Notifications panel (right) -->
      <div class="flex w-80 flex-shrink-0 flex-col rounded-xl border border-slate-700/50 bg-slate-800/40 overflow-hidden">
        <div class="border-b border-slate-700/50 px-4 py-3 flex-shrink-0">
          <div class="flex items-center justify-between mb-3">
            <div class="flex items-center gap-2">
              <Bell class="h-4 w-4 text-slate-300" />
              <p class="text-sm font-medium text-white">Сповіщення</p>
              <span v-if="notifStore.unreadCount > 0" class="flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-xs font-bold text-white">
                {{ notifStore.unreadCount }}
              </span>
            </div>
            <button @click="notifStore.markAllRead()" class="text-xs text-slate-500 hover:text-slate-300 transition-colors">Очистити всі</button>
          </div>
          <!-- Filter tabs -->
          <div class="flex gap-1 flex-wrap">
            <button
              v-for="f in filters"
              :key="f.value"
              @click="activeFilter = f.value"
              :class="[
                'rounded-md px-2.5 py-1 text-xs font-medium transition-colors',
                activeFilter === f.value ? 'bg-slate-700 text-white' : 'text-slate-500 hover:text-white'
              ]"
            >
              {{ f.label }}
            </button>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto divide-y divide-slate-700/30">
          <div
            v-for="notif in filteredNotifs"
            :key="notif.id"
            :class="[
              'px-4 py-3.5 cursor-pointer hover:bg-slate-700/20 transition-colors',
              !notif.read && 'bg-slate-700/10'
            ]"
          >
            <div class="flex items-start gap-3">
              <div :class="['flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg border', severityColor[notif.severity]]">
                <component :is="severityIcon[notif.severity]" class="h-3.5 w-3.5" />
              </div>
              <div class="flex-1 min-w-0">
                <p class="text-xs font-medium text-slate-200 leading-snug">{{ notif.message }}</p>
                <div class="mt-1 flex items-center gap-2 text-xs text-slate-500">
                  <span v-if="notif.robotName" class="flex items-center gap-1">
                    <Bot class="h-3 w-3" />{{ notif.robotName }}
                  </span>
                  <span v-if="notif.zone">· {{ notif.zone }}</span>
                </div>
                <p class="mt-1 text-xs text-slate-600">{{ notif.time }}</p>
              </div>
              <span v-if="!notif.read" class="mt-1.5 h-2 w-2 flex-shrink-0 rounded-full" :class="severityDot[notif.severity]" />
            </div>
          </div>

          <div v-if="filteredNotifs.length === 0" class="flex flex-col items-center justify-center py-12 text-slate-500">
            <BellOff class="h-8 w-8 mb-2 opacity-40" />
            <p class="text-sm">Немає сповіщень</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.robot-pos  { transition: cx 1.8s linear, cy 1.8s linear; }
.robot-text { transition: x  1.8s linear, y  1.8s linear; }

@keyframes pulse-ring {
  0%   { r: 14; opacity: 0.8; }
  100% { r: 26; opacity: 0; }
}
.pulse-ring      { animation: pulse-ring 1.5s ease-out infinite; }
.pulse-ring-slow { animation: pulse-ring 2s   ease-out infinite; }
</style>
