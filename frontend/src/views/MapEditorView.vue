<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { MousePointer2, Square, Eraser, Trash2, RotateCcw, Check, ZoomIn, ZoomOut, Maximize2 } from '@lucide/vue'
import { useMapStore, ZONE_STYLE } from '@/stores/map'
import type { Room } from '@/stores/map'

const mapStore = useMapStore()
const svgRef   = ref<SVGSVGElement | null>(null)

type Tool = 'select' | 'room' | 'zone-a' | 'zone-b' | 'zone-c' | 'restricted' | 'erase'
const activeTool = ref<Tool>('select')

const tools: { id: Tool; label: string; color?: string; icon?: unknown }[] = [
  { id: 'select',     label: 'Вибір',      icon: MousePointer2 },
  { id: 'room',       label: 'Кімната',    icon: Square },
  { id: 'zone-a',     label: 'Зона A',     color: 'bg-blue-500' },
  { id: 'zone-b',     label: 'Зона B',     color: 'bg-emerald-500' },
  { id: 'zone-c',     label: 'Зона C',     color: 'bg-amber-500' },
  { id: 'restricted', label: 'Заборонена', color: 'bg-red-500' },
  { id: 'erase',      label: 'Видалити',   icon: Eraser },
]

const hintText: Record<Tool, string> = {
  select:     'Клік — вибір. Перетягніть — переміщення',
  room:       'Клік + перетягніть для малювання кімнати',
  'zone-a':   'Клікніть на кімнату — Зона A',
  'zone-b':   'Клікніть на кімнату — Зона B',
  'zone-c':   'Клікніть на кімнату — Зона C',
  restricted: 'Клікніть на кімнату — Заборонена зона',
  erase:      'Клікніть на кімнату — видалити',
}

// ── Zoom / Pan ─────────────────────────────────────────────────────────────
const zoom = ref(1)
const panX = ref(0)
const panY = ref(0)

const contentTransform = computed(() => `translate(${panX.value},${panY.value}) scale(${zoom.value})`)
const zoomPct          = computed(() => Math.round(zoom.value * 100))

function fitView() {
  const svg = svgRef.value
  if (!svg) return
  const r = svg.getBoundingClientRect()
  const z = Math.min(r.width / 860, r.height / 540) * 0.88
  zoom.value = z
  panX.value = (r.width  - 800 * z) / 2
  panY.value = (r.height - 500 * z) / 2
}

function zoomBy(factor: number, cx?: number, cy?: number) {
  const svg = svgRef.value
  if (!svg) return
  const r  = svg.getBoundingClientRect()
  const mx = cx ?? r.width  / 2
  const my = cy ?? r.height / 2
  const lx = (mx - panX.value) / zoom.value
  const ly = (my - panY.value) / zoom.value
  const nz = Math.max(0.15, Math.min(8, zoom.value * factor))
  panX.value = mx - lx * nz
  panY.value = my - ly * nz
  zoom.value = nz
}

function onWheel(e: WheelEvent) {
  e.preventDefault()
  const r  = svgRef.value!.getBoundingClientRect()
  zoomBy(e.deltaY < 0 ? 1.12 : 1 / 1.12, e.clientX - r.left, e.clientY - r.top)
}

onMounted(() => {
  svgRef.value!.addEventListener('wheel', onWheel, { passive: false })
  fitView()
})
onUnmounted(() => { svgRef.value?.removeEventListener('wheel', onWheel) })

// ── Selection ──────────────────────────────────────────────────────────────
const selectedRoomId = ref<string | null>(null)
const selectedRoom   = computed(() => mapStore.rooms.find(r => r.id === selectedRoomId.value) ?? null)

// ── Drawing / Dragging / Panning state ────────────────────────────────────
const drawing  = ref<{ sx: number; sy: number; x: number; y: number; w: number; h: number } | null>(null)
const dragging = ref<{ id: string; ox: number; oy: number } | null>(null)
const panning  = ref<{ sx: number; sy: number; spx: number; spy: number } | null>(null)

// ── Coordinate helper (screen → logical canvas) ────────────────────────────
function toLogical(e: MouseEvent) {
  const r = svgRef.value!.getBoundingClientRect()
  return {
    x: (e.clientX - r.left - panX.value) / zoom.value,
    y: (e.clientY - r.top  - panY.value) / zoom.value,
  }
}

function snap(v: number) { return Math.round(v / 20) * 20 }

// ── Mouse handlers ─────────────────────────────────────────────────────────
function startPan(e: MouseEvent) {
  panning.value = { sx: e.clientX, sy: e.clientY, spx: panX.value, spy: panY.value }
  e.preventDefault()
}

function onBgMouseDown(e: MouseEvent) {
  if (e.button === 1) { startPan(e); return }
  if (e.button !== 0) return
  selectedRoomId.value = null
  if (activeTool.value === 'room') {
    const { x, y } = toLogical(e)
    const sx = snap(x), sy = snap(y)
    drawing.value = { sx, sy, x: sx, y: sy, w: 0, h: 0 }
    e.preventDefault()
  }
}

function onMouseMove(e: MouseEvent) {
  if (panning.value) {
    panX.value = panning.value.spx + (e.clientX - panning.value.sx)
    panY.value = panning.value.spy + (e.clientY - panning.value.sy)
    return
  }
  if (!drawing.value && !dragging.value) return
  const { x, y } = toLogical(e)

  if (drawing.value) {
    const cx = snap(x), cy = snap(y)
    drawing.value = {
      sx: drawing.value.sx, sy: drawing.value.sy,
      x: Math.min(drawing.value.sx, cx), y: Math.min(drawing.value.sy, cy),
      w: Math.abs(cx - drawing.value.sx), h: Math.abs(cy - drawing.value.sy),
    }
  } else if (dragging.value) {
    const { id, ox, oy } = dragging.value
    mapStore.updateRoom(id, { x: snap(x - ox), y: snap(y - oy) }, true)
  }
}

function onMouseUp() {
  if (panning.value)  { panning.value  = null; return }
  if (drawing.value)  {
    const { x, y, w, h } = drawing.value
    if (w >= 40 && h >= 40) {
      const id  = `room-${Date.now()}`
      mapStore.addRoom({ id, label: `Кімната ${mapStore.rooms.length + 1}`, zone: null, x, y, w, h })
      selectedRoomId.value = id
    }
    drawing.value = null
  }
  if (dragging.value) { mapStore.save(); dragging.value = null }
}

function onRoomMouseDown(e: MouseEvent, room: Room) {
  if (e.button === 1) { startPan(e); return }
  if (activeTool.value === 'room') return  // bubble → onBgMouseDown → start drawing
  e.stopPropagation()

  if (activeTool.value === 'select') {
    selectedRoomId.value = room.id
    const { x, y } = toLogical(e)
    dragging.value = { id: room.id, ox: x - room.x, oy: y - room.y }
  } else if (activeTool.value === 'erase') {
    mapStore.deleteRoom(room.id)
    if (selectedRoomId.value === room.id) selectedRoomId.value = null
  } else if (activeTool.value.startsWith('zone-') || activeTool.value === 'restricted') {
    const z = activeTool.value === 'restricted' ? 'restricted'
            : (activeTool.value.replace('zone-', '') as 'a' | 'b' | 'c')
    mapStore.updateRoom(room.id, { zone: z })
    selectedRoomId.value = room.id
  }
}

// ── Selected room actions ──────────────────────────────────────────────────
function deleteSelectedRoom() {
  if (!selectedRoomId.value) return
  mapStore.deleteRoom(selectedRoomId.value)
  selectedRoomId.value = null
}
function onRoomLabelInput(e: Event) {
  if (selectedRoomId.value)
    mapStore.updateRoom(selectedRoomId.value, { label: (e.target as HTMLInputElement).value })
}
function onRoomZoneChange(e: Event) {
  if (selectedRoomId.value) {
    const v = (e.target as HTMLSelectElement).value
    mapStore.updateRoom(selectedRoomId.value, { zone: (v || null) as Room['zone'] })
  }
}

// ── Cursor ─────────────────────────────────────────────────────────────────
const svgCursor = computed(() => {
  if (panning.value)            return 'grabbing'
  if (activeTool.value === 'room')  return 'crosshair'
  if (activeTool.value === 'erase') return 'not-allowed'
  return 'default'
})

// ── Zone stats ─────────────────────────────────────────────────────────────
const zoneStats = computed(() => {
  const c: Record<string, number> = { a: 0, b: 0, c: 0, restricted: 0 }
  mapStore.rooms.forEach(r => { if (r.zone) c[r.zone]++ })
  return [
    { key: 'a',          name: 'Зона A',     color: 'bg-blue-500',    count: c.a },
    { key: 'b',          name: 'Зона B',     color: 'bg-emerald-500', count: c.b },
    { key: 'c',          name: 'Зона C',     color: 'bg-amber-500',   count: c.c },
    { key: 'restricted', name: 'Заборонена', color: 'bg-red-500',     count: c.restricted },
  ]
})

// ── Save / Reset ───────────────────────────────────────────────────────────
const savedFlash       = ref(false)
const showResetConfirm = ref(false)

function saveMap() {
  mapStore.save()
  savedFlash.value = true
  setTimeout(() => { savedFlash.value = false }, 1500)
}
function confirmReset() {
  mapStore.reset()
  selectedRoomId.value   = null
  showResetConfirm.value = false
  setTimeout(fitView, 50)
}
</script>

<template>
  <div class="flex flex-col gap-4" style="height: calc(100vh - 88px);">
    <!-- Header -->
    <div class="flex items-center justify-between flex-shrink-0">
      <div>
        <h1 class="text-xl font-semibold text-white">Карта приміщення</h1>
        <p class="text-sm text-slate-400">Налаштування зон патрулювання</p>
      </div>
      <div class="flex items-center gap-2">
        <template v-if="!showResetConfirm">
          <button
            @click="showResetConfirm = true"
            class="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-300 hover:bg-slate-800 transition-colors"
          >
            <RotateCcw class="h-3.5 w-3.5" />
            Скинути
          </button>
        </template>
        <template v-else>
          <span class="text-xs text-slate-400">Скинути до початкових?</span>
          <button @click="showResetConfirm = false" class="rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-400 hover:bg-slate-800 transition-colors">Ні</button>
          <button @click="confirmReset" class="rounded-lg bg-red-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-500 transition-colors">Скинути</button>
        </template>
        <button
          @click="saveMap"
          class="flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 transition-colors"
        >
          <Check v-if="savedFlash" class="h-4 w-4" />
          {{ savedFlash ? 'Збережено!' : 'Зберегти карту' }}
        </button>
      </div>
    </div>

    <div class="flex flex-1 gap-4 overflow-hidden min-h-0">

      <!-- Left toolbar -->
      <div class="flex w-44 flex-shrink-0 flex-col gap-1 rounded-xl border border-slate-700/50 bg-slate-800/40 p-3">
        <p class="mb-1 px-2 text-xs font-semibold uppercase tracking-wider text-slate-500">Інструменти</p>
        <button
          v-for="tool in tools"
          :key="tool.id"
          @click="activeTool = tool.id"
          :class="[
            'flex items-center gap-2 rounded-lg px-3 py-2 text-left transition-colors',
            activeTool === tool.id ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-white hover:bg-slate-700/50'
          ]"
        >
          <span v-if="(tool as any).color" class="h-3 w-3 rounded-sm flex-shrink-0" :class="(tool as any).color" />
          <component v-else :is="(tool as any).icon" class="h-3.5 w-3.5 flex-shrink-0" />
          <span class="text-xs">{{ tool.label }}</span>
        </button>

        <div class="mt-auto rounded-lg bg-slate-900/60 p-3 space-y-2">
          <p class="text-xs text-slate-500 leading-relaxed">{{ hintText[activeTool] }}</p>
          <p class="text-xs text-slate-600 leading-relaxed">Колесо миші — зум. Середня кнопка — переміщення</p>
        </div>
      </div>

      <!-- Map canvas -->
      <div class="relative flex-1 overflow-hidden rounded-xl border border-slate-700/50 bg-slate-900/50">
        <svg
          ref="svgRef"
          class="w-full h-full select-none"
          :style="{ cursor: svgCursor }"
          @mousedown="onBgMouseDown"
          @mousemove="onMouseMove"
          @mouseup="onMouseUp"
          @mouseleave="onMouseUp"
        >
          <defs>
            <pattern id="grid-editor" width="20" height="20" patternUnits="userSpaceOnUse">
              <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(71,85,105,0.2)" stroke-width="0.5"/>
            </pattern>
          </defs>

          <g :transform="contentTransform">
            <!-- Infinite grid -->
            <rect x="-5000" y="-5000" width="15000" height="12000" fill="url(#grid-editor)" />

            <!-- Working area boundary -->
            <rect x="0" y="0" width="800" height="500"
              fill="none" stroke="rgba(71,85,105,0.35)" stroke-width="1" stroke-dasharray="6,4" />
            <text x="803" y="12" fill="rgba(71,85,105,0.5)" font-size="9" font-family="system-ui">800×500</text>

            <!-- Rooms -->
            <g
              v-for="room in mapStore.rooms"
              :key="room.id"
              @mousedown="onRoomMouseDown($event, room)"
              :style="{ cursor: activeTool === 'select' ? 'grab' : 'pointer' }"
            >
              <rect
                :x="room.x" :y="room.y" :width="room.w" :height="room.h"
                :fill="ZONE_STYLE[room.zone ?? 'none'].fill"
                :stroke="selectedRoomId === room.id ? '#60a5fa' : ZONE_STYLE[room.zone ?? 'none'].stroke"
                :stroke-width="selectedRoomId === room.id ? 2.5 : 1.5"
              />
              <rect
                v-if="selectedRoomId === room.id"
                :x="room.x" :y="room.y" :width="room.w" :height="room.h"
                fill="none" stroke="#60a5fa" stroke-width="1" stroke-dasharray="4,3" opacity="0.4"
                style="pointer-events: none"
              />
              <text
                :x="room.x + room.w / 2" :y="room.y + room.h / 2 - (room.zone ? 8 : 0)"
                text-anchor="middle" fill="rgba(148,163,184,0.9)" font-size="12" font-family="system-ui"
                style="pointer-events: none"
              >{{ room.label }}</text>
              <text
                v-if="room.zone"
                :x="room.x + room.w / 2" :y="room.y + room.h / 2 + 10"
                text-anchor="middle" :fill="ZONE_STYLE[room.zone].labelColor"
                font-size="10" font-family="system-ui" opacity="0.8"
                style="pointer-events: none"
              >{{ ZONE_STYLE[room.zone].label }}</text>
            </g>

            <!-- Drawing preview -->
            <rect
              v-if="drawing && drawing.w >= 4 && drawing.h >= 4"
              :x="drawing.x" :y="drawing.y" :width="drawing.w" :height="drawing.h"
              fill="rgba(59,130,246,0.08)" stroke="rgba(59,130,246,0.7)"
              stroke-width="1.5" stroke-dasharray="6,3" style="pointer-events: none"
            />
          </g>
        </svg>

        <!-- Zoom controls overlay (bottom-right) -->
        <div class="absolute bottom-3 right-3 flex items-center gap-1.5">
          <div class="flex items-center gap-0.5 rounded-lg border border-slate-700/60 bg-slate-900/90 px-1.5 py-1 backdrop-blur-sm">
            <button @click="zoomBy(1/1.25)" class="rounded p-1 text-slate-400 hover:text-white hover:bg-slate-700 transition-colors">
              <ZoomOut class="h-3.5 w-3.5" />
            </button>
            <span class="w-11 text-center text-xs font-mono text-slate-300 tabular-nums">{{ zoomPct }}%</span>
            <button @click="zoomBy(1.25)" class="rounded p-1 text-slate-400 hover:text-white hover:bg-slate-700 transition-colors">
              <ZoomIn class="h-3.5 w-3.5" />
            </button>
          </div>
          <button
            @click="fitView"
            title="Вписати в екран"
            class="rounded-lg border border-slate-700/60 bg-slate-900/90 p-1.5 text-slate-400 hover:text-white hover:bg-slate-700 transition-colors backdrop-blur-sm"
          >
            <Maximize2 class="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <!-- Right panel -->
      <div class="flex w-52 flex-shrink-0 flex-col gap-3 overflow-y-auto">

        <!-- Selected room -->
        <div v-if="selectedRoom" class="rounded-xl border border-blue-500/30 bg-slate-800/40 p-4">
          <div class="flex items-center justify-between mb-3">
            <p class="text-xs font-semibold uppercase tracking-wider text-blue-400">Кімната</p>
            <button @click="deleteSelectedRoom" class="text-slate-600 hover:text-red-400 transition-colors">
              <Trash2 class="h-3.5 w-3.5" />
            </button>
          </div>
          <div class="space-y-3">
            <div>
              <label class="mb-1 block text-xs text-slate-400">Назва</label>
              <input
                :value="selectedRoom.label"
                @input="onRoomLabelInput"
                class="w-full rounded-md border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-white outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-slate-400">Зона</label>
              <select
                :value="selectedRoom.zone ?? ''"
                @change="onRoomZoneChange"
                class="w-full rounded-md border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-white outline-none focus:border-blue-500 cursor-pointer"
              >
                <option value="">Без зони</option>
                <option value="a">Зона A</option>
                <option value="b">Зона B</option>
                <option value="c">Зона C</option>
                <option value="restricted">Заборонена</option>
              </select>
            </div>
            <p class="text-xs text-slate-500">{{ selectedRoom.w }}×{{ selectedRoom.h }} · {{ selectedRoom.x }},{{ selectedRoom.y }}</p>
          </div>
        </div>

        <!-- Zone stats -->
        <div class="rounded-xl border border-slate-700/50 bg-slate-800/40 p-4">
          <p class="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">Зони</p>
          <div class="space-y-2.5">
            <div v-for="z in zoneStats" :key="z.key" class="flex items-center justify-between">
              <div class="flex items-center gap-2">
                <span class="h-2.5 w-2.5 rounded-sm flex-shrink-0" :class="z.color" />
                <span class="text-xs text-slate-300">{{ z.name }}</span>
              </div>
              <span class="text-xs font-semibold text-slate-400">{{ z.count }}</span>
            </div>
          </div>
        </div>

        <!-- Rooms list -->
        <div class="rounded-xl border border-slate-700/50 bg-slate-800/40 p-4">
          <p class="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Кімнати ({{ mapStore.rooms.length }})
          </p>
          <div class="space-y-1">
            <div
              v-for="room in mapStore.rooms"
              :key="room.id"
              @click="() => { selectedRoomId = room.id; activeTool = 'select' }"
              :class="[
                'flex items-center gap-2 rounded-md px-2 py-1 cursor-pointer transition-colors text-xs',
                selectedRoomId === room.id ? 'bg-blue-500/10 text-blue-300' : 'text-slate-400 hover:bg-slate-700/20'
              ]"
            >
              <span class="h-2 w-2 flex-shrink-0 rounded-sm"
                :class="room.zone === 'a' ? 'bg-blue-500' : room.zone === 'b' ? 'bg-emerald-500' : room.zone === 'c' ? 'bg-amber-500' : room.zone === 'restricted' ? 'bg-red-500' : 'bg-slate-600'"
              />
              <span class="truncate">{{ room.label }}</span>
            </div>
          </div>
        </div>

      </div>
    </div>
  </div>
</template>
