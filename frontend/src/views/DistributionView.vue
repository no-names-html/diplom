<script setup lang="ts">
import { ref, computed } from 'vue'
import { Bot, ChevronDown, AlertTriangle, CheckCircle2, Clock, ArrowRightLeft } from '@lucide/vue'
import { useRobotsStore } from '@/stores/robots'
import { useMapStore, ZONE_STYLE } from '@/stores/map'

const robotsStore = useRobotsStore()
const mapStore    = useMapStore()
const saving = ref<string | null>(null)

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

const ZONE_BASE = [
  { id: 'a',          name: 'Зона A',      color: 'blue',    priority: 'high'     },
  { id: 'b',          name: 'Зона B',      color: 'emerald', priority: 'medium'   },
  { id: 'c',          name: 'Зона C',      color: 'amber',   priority: 'medium'   },
  { id: 'restricted', name: 'Заборонена',  color: 'red',     priority: 'critical' },
]

const ZONE_DEFS = computed(() =>
  ZONE_BASE.map(z => {
    const rooms = mapStore.rooms.filter(r => r.zone === z.id)
    return {
      ...z,
      description: rooms.length ? rooms.map(r => r.label).join(', ') : 'Немає кімнат',
      area: rooms.length ? `${rooms.reduce((s, r) => s + Math.round(r.w * r.h / 1000), 0)} м²` : '—',
    }
  })
)

const colorMap: Record<string, { border: string; bg: string; dot: string; btn: string }> = {
  blue:    { border: 'border-blue-500/30',    bg: 'bg-blue-500/5',    dot: 'bg-blue-500',    btn: 'bg-blue-500/20 hover:bg-blue-500/30 text-blue-300'          },
  emerald: { border: 'border-emerald-500/30', bg: 'bg-emerald-500/5', dot: 'bg-emerald-500', btn: 'bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300' },
  amber:   { border: 'border-amber-500/30',   bg: 'bg-amber-500/5',   dot: 'bg-amber-500',   btn: 'bg-amber-500/20 hover:bg-amber-500/30 text-amber-300'       },
  red:     { border: 'border-red-500/30',     bg: 'bg-red-500/5',     dot: 'bg-red-500',     btn: 'bg-red-500/20 hover:bg-red-500/30 text-red-300'             },
}

const statusColor: Record<string, string> = {
  patrol: 'bg-blue-500/10 text-blue-400', alert: 'bg-red-500/10 text-red-400',
  charging: 'bg-amber-500/10 text-amber-400', online: 'bg-emerald-500/10 text-emerald-400',
  offline: 'bg-slate-500/10 text-slate-400',
}
const statusLabel: Record<string, string> = {
  patrol: 'Патрулює', alert: 'Тривога', charging: 'Заряджається', online: 'Онлайн', offline: 'Офлайн',
}
const priorityLabel: Record<string, string> = { high: 'Висока', medium: 'Середня', critical: 'Критична' }
const priorityColor: Record<string, string> = {
  high: 'bg-blue-500/10 text-blue-300', medium: 'bg-slate-600/40 text-slate-300', critical: 'bg-red-500/10 text-red-300',
}

const robotStatusConfig: Record<string, { stroke: string; fill: string }> = {
  patrol:   { stroke: 'rgb(59,130,246)',  fill: 'rgba(59,130,246,0.35)'  },
  alert:    { stroke: 'rgb(239,68,68)',   fill: 'rgba(239,68,68,0.35)'   },
  charging: { stroke: 'rgb(245,158,11)',  fill: 'rgba(245,158,11,0.25)'  },
  online:   { stroke: 'rgb(16,185,129)', fill: 'rgba(16,185,129,0.25)'  },
  offline:  { stroke: 'rgb(100,116,139)', fill: 'rgba(100,116,139,0.2)' },
}

function robotsInZone(zoneName: string) {
  return robotsStore.robots.filter(r => r.zone === zoneName)
}

function availableForZone(zoneName: string) {
  return robotsStore.robots.filter(r => r.zone !== zoneName)
}

function coverageStatus(zoneName: string) {
  const bots = robotsInZone(zoneName)
  if (!bots.length) return 'none'
  const active = bots.filter(r => r.status !== 'offline').length
  return !active ? 'none' : active < bots.length ? 'partial' : 'full'
}

const fullCount = computed(() => ZONE_DEFS.value.filter(z => coverageStatus(z.name) === 'full').length)
const partCount = computed(() => ZONE_DEFS.value.filter(z => coverageStatus(z.name) === 'partial').length)
const noneCount = computed(() => ZONE_DEFS.value.filter(z => coverageStatus(z.name) === 'none').length)

const openAddZone   = ref<string | null>(null)
const openMoveRobot = ref<string | null>(null)

async function assignRobot(robotId: string, zoneName: string) {
  if (saving.value) return
  saving.value = robotId
  try {
    await robotsStore.saveSettings(robotId, { zone: zoneName })
  } finally {
    saving.value = null
    openAddZone.value = null
    openMoveRobot.value = null
  }
}

function toggleAdd(zoneId: string) {
  openAddZone.value = openAddZone.value === zoneId ? null : zoneId
  openMoveRobot.value = null
}

function toggleMove(robotId: string) {
  openMoveRobot.value = openMoveRobot.value === robotId ? null : robotId
  openAddZone.value = null
}
</script>

<template>
  <div class="flex h-full flex-col gap-5" style="height: calc(100vh - 88px);">
    <!-- Header -->
    <div class="flex items-center justify-between flex-shrink-0">
      <div>
        <h1 class="text-xl font-semibold text-white">Розподіл роботів</h1>
        <p class="text-sm text-slate-400">Призначення роботів по зонах охорони</p>
      </div>
    </div>

    <!-- Summary bar -->
    <div class="flex gap-3 flex-shrink-0">
      <div v-if="fullCount > 0" class="flex items-center gap-2 rounded-lg border border-emerald-500/20 bg-emerald-500/5 px-4 py-2">
        <CheckCircle2 class="h-4 w-4 text-emerald-400" />
        <span class="text-sm text-emerald-300">{{ fullCount }} {{ fullCount === 1 ? 'зона повністю покрита' : 'зони повністю покриті' }}</span>
      </div>
      <div v-if="partCount > 0" class="flex items-center gap-2 rounded-lg border border-amber-500/20 bg-amber-500/5 px-4 py-2">
        <Clock class="h-4 w-4 text-amber-400" />
        <span class="text-sm text-amber-300">{{ partCount }} {{ partCount === 1 ? 'зона часткове покриття' : 'зони часткове покриття' }}</span>
      </div>
      <div v-if="noneCount > 0" class="flex items-center gap-2 rounded-lg border border-red-500/20 bg-red-500/5 px-4 py-2">
        <AlertTriangle class="h-4 w-4 text-red-400" />
        <span class="text-sm text-red-300">{{ noneCount }} {{ noneCount === 1 ? 'зона без роботів' : 'зони без роботів' }}</span>
      </div>
    </div>

    <div class="flex flex-1 gap-4 overflow-hidden min-h-0">
      <!-- Zones list (left) -->
      <div class="flex w-96 flex-col gap-3 overflow-y-auto flex-shrink-0 pr-1">
        <div
          v-for="zone in ZONE_DEFS"
          :key="zone.id"
          :class="['rounded-xl border p-4', colorMap[zone.color].border, colorMap[zone.color].bg]"
        >
          <!-- Zone header -->
          <div class="flex items-start justify-between">
            <div class="flex items-center gap-2">
              <span class="h-3 w-3 rounded-full" :class="colorMap[zone.color].dot" />
              <h3 class="font-semibold text-white">{{ zone.name }}</h3>
            </div>
            <div class="flex items-center gap-2">
              <span :class="['rounded px-2 py-0.5 text-xs', priorityColor[zone.priority]]">{{ priorityLabel[zone.priority] }}</span>
              <span v-if="coverageStatus(zone.name) === 'full'" class="flex items-center gap-1 text-xs text-emerald-400">
                <CheckCircle2 class="h-3.5 w-3.5" />Покрито
              </span>
              <span v-else-if="coverageStatus(zone.name) === 'partial'" class="flex items-center gap-1 text-xs text-amber-400">
                <Clock class="h-3.5 w-3.5" />Частково
              </span>
              <span v-else class="flex items-center gap-1 text-xs text-red-400">
                <AlertTriangle class="h-3.5 w-3.5" />Не покрито
              </span>
            </div>
          </div>
          <p class="mt-1 text-xs text-slate-400">{{ zone.description }} · {{ zone.area }}</p>

          <!-- Robot list -->
          <div class="mt-3 space-y-2">
            <p class="text-xs font-medium text-slate-400">Призначені роботи ({{ robotsInZone(zone.name).length }})</p>
            <div v-if="!robotsInZone(zone.name).length" class="rounded-lg border border-dashed border-slate-600 py-3 text-center text-xs text-slate-500">
              Немає призначених роботів
            </div>
            <template v-for="robot in robotsInZone(zone.name)" :key="robot.id">
              <!-- Normal robot row -->
              <div v-if="openMoveRobot !== robot.id" class="flex items-center gap-2 rounded-lg bg-slate-800/60 px-3 py-2">
                <div class="flex h-7 w-7 items-center justify-center rounded-md bg-slate-700">
                  <Bot class="h-3.5 w-3.5 text-slate-300" />
                </div>
                <div class="flex-1 min-w-0">
                  <p class="text-sm font-medium text-white">{{ robot.name }}</p>
                  <p class="text-xs text-slate-500">{{ robot.model }}</p>
                </div>
                <span :class="['rounded px-2 py-0.5 text-xs', statusColor[robot.status]]">{{ statusLabel[robot.status] }}</span>
                <button
                  @click="toggleMove(robot.id)"
                  class="ml-1 text-slate-600 hover:text-blue-400 transition-colors"
                  title="Перемістити до іншої зони"
                >
                  <ArrowRightLeft class="h-3.5 w-3.5" />
                </button>
              </div>
              <!-- Zone picker -->
              <div v-else class="rounded-lg bg-slate-800/60 px-3 py-2.5">
                <p class="mb-2 text-xs text-slate-400">Перемістити <span class="font-medium text-white">{{ robot.name }}</span> до:</p>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="tz in ZONE_DEFS.filter(z => z.name !== zone.name)"
                    :key="tz.id"
                    @click="assignRobot(robot.id, tz.name)"
                    :disabled="saving === robot.id"
                    :class="['rounded px-2.5 py-1 text-xs font-medium transition-colors disabled:opacity-50', colorMap[tz.color].btn]"
                  >
                    {{ tz.name }}
                  </button>
                  <button
                    @click="openMoveRobot = null"
                    class="rounded px-2.5 py-1 text-xs text-slate-500 hover:text-slate-300 transition-colors"
                  >
                    Скасувати
                  </button>
                </div>
              </div>
            </template>
          </div>

          <!-- Add robot button -->
          <div class="relative mt-2">
            <button
              @click="toggleAdd(zone.id)"
              :disabled="!availableForZone(zone.name).length"
              class="flex w-full items-center justify-center gap-2 rounded-lg border border-dashed border-slate-600 py-2 text-xs text-slate-500 hover:border-slate-500 hover:text-slate-300 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <Bot class="h-3.5 w-3.5" />
              Додати робота
              <ChevronDown class="h-3 w-3 transition-transform" :class="openAddZone === zone.id ? 'rotate-180' : ''" />
            </button>

            <!-- Robot dropdown -->
            <div
              v-if="openAddZone === zone.id"
              class="absolute bottom-full left-0 right-0 mb-1 z-10 rounded-lg border border-slate-700 bg-slate-800 shadow-xl overflow-hidden"
            >
              <button
                v-for="robot in availableForZone(zone.name)"
                :key="robot.id"
                @click="assignRobot(robot.id, zone.name)"
                :disabled="saving === robot.id"
                class="flex w-full items-center gap-3 px-3 py-2 text-left hover:bg-slate-700/50 transition-colors disabled:opacity-50"
              >
                <div class="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-md bg-slate-700">
                  <Bot class="h-3.5 w-3.5 text-slate-300" />
                </div>
                <div class="flex-1 min-w-0">
                  <p class="text-xs font-medium text-white">{{ robot.name }}</p>
                  <p class="text-xs text-slate-500">Зараз: {{ robot.zone }}</p>
                </div>
                <span :class="['rounded px-1.5 py-0.5 text-xs', statusColor[robot.status]]">{{ statusLabel[robot.status] }}</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Map overview (right) -->
      <div class="flex-1 rounded-xl border border-slate-700/50 bg-slate-900/50 overflow-hidden">
        <div class="border-b border-slate-700/50 px-4 py-3 flex items-center justify-between">
          <p class="text-sm font-medium text-white">Карта розподілу</p>
          <div class="flex items-center gap-4 text-xs text-slate-400">
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-blue-500" /> Зона A</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-emerald-500" /> Зона B</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-amber-500" /> Зона C</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-red-500" /> Заборонена</span>
          </div>
        </div>
        <div class="p-4 h-full">
          <svg :viewBox="mapViewBox" class="w-full h-full" style="max-height: calc(100% - 20px)">
            <defs>
              <pattern id="grid2" width="20" height="20" patternUnits="userSpaceOnUse">
                <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(71,85,105,0.15)" stroke-width="0.5"/>
              </pattern>
            </defs>
            <rect width="800" height="500" fill="url(#grid2)" />

            <!-- Floor plan from map editor -->
            <g v-for="room in mapStore.rooms" :key="room.id">
              <rect
                :x="room.x" :y="room.y" :width="room.w" :height="room.h"
                :fill="ZONE_STYLE[room.zone ?? 'none'].fill"
                :stroke="ZONE_STYLE[room.zone ?? 'none'].stroke"
                stroke-width="1.5"
              />
              <text
                :x="room.x + room.w / 2"
                :y="room.y + room.h / 2 - (room.zone ? 8 : 0)"
                text-anchor="middle"
                :fill="room.zone === 'restricted' ? 'rgba(252,165,165,0.8)' : 'rgba(148,163,184,0.8)'"
                font-size="11" font-family="system-ui"
              >{{ room.label }}</text>
              <text
                v-if="room.zone"
                :x="room.x + room.w / 2" :y="room.y + room.h / 2 + 10"
                text-anchor="middle" :fill="ZONE_STYLE[room.zone].labelColor"
                font-size="10" font-family="system-ui" opacity="0.8"
              >{{ room.zone === 'restricted' ? '🔒 Заборонено' : ZONE_STYLE[room.zone].label }}</text>
            </g>

            <!-- Robot positions (live from store) -->
            <g v-for="robot in robotsStore.robots" :key="robot.id">
              <circle
                :cx="robot.position.x" :cy="robot.position.y" r="13"
                :fill="robotStatusConfig[robot.status].fill"
                :stroke="robotStatusConfig[robot.status].stroke"
                stroke-width="1.5"
                class="robot-pos"
              />
              <text
                :x="robot.position.x" :y="robot.position.y + 4"
                text-anchor="middle" fill="white" font-size="9" font-family="system-ui" font-weight="600"
                class="robot-text"
              >{{ robot.name[0] }}</text>
              <text
                :x="robot.position.x" :y="robot.position.y - 17"
                text-anchor="middle" fill="rgba(226,232,240,0.9)" font-size="9" font-family="system-ui"
                class="robot-text"
              >{{ robot.name }}</text>
            </g>
          </svg>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.robot-pos  { transition: cx 1.8s linear, cy 1.8s linear; }
.robot-text { transition: x  1.8s linear, y  1.8s linear; }
</style>
