<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Bot, Save, Camera, Mic, Thermometer, Radio } from '@lucide/vue'
import { useRobotsStore } from '@/stores/robots'
import type { Robot } from '@/stores/robots'

const route = useRoute()
const router = useRouter()
const robotsStore = useRobotsStore()

const robot = computed(() => robotsStore.robots.find(r => r.id === route.params.id))

// Editable local copy — initialized ONCE, never overwritten by telemetry updates
const form = ref<Partial<Robot>>({})
const formInitialized = ref(false)

watch(robot, (r) => {
  if (r && !formInitialized.value) {
    form.value = {
      name:        r.name,
      zone:        r.zone,
      patrolType:  r.patrolType,
      patrolSpeed: r.patrolSpeed,
      sensitivity: r.sensitivity,
      sensors:     { ...r.sensors },
      schedule:    { ...r.schedule, days: [...r.schedule.days] },
    }
    formInitialized.value = true
  }
}, { immediate: true })

const saving = ref(false)
async function save() {
  if (!robot.value) return
  saving.value = true
  try {
    await robotsStore.saveSettings(robot.value.id, form.value)
  } finally {
    saving.value = false
  }
}

function toggleDay(idx: number) {
  if (!form.value.schedule) return
  const days = form.value.schedule.days
  const pos = days.indexOf(idx)
  if (pos >= 0) days.splice(pos, 1)
  else days.push(idx)
}

const activeTab = ref<'general' | 'patrol' | 'schedule' | 'sensors'>('general')
const tabs = [
  { id: 'general', label: 'Загальне' },
  { id: 'patrol', label: 'Патрулювання' },
  { id: 'schedule', label: 'Розклад' },
  { id: 'sensors', label: 'Сенсори' },
] as const

const dayLabels = ['Нд', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб']

const statusColor: Record<string, string> = {
  patrol: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
  alert: 'bg-red-500/10 text-red-400 border-red-500/30',
  charging: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
  online: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  offline: 'bg-slate-500/10 text-slate-400 border-slate-500/30',
}
const statusLabel: Record<string, string> = {
  patrol: 'Патрулює', alert: 'Тривога', charging: 'Заряджається', online: 'Онлайн', offline: 'Офлайн',
}
</script>

<template>
  <div v-if="robot" class="space-y-6">
    <!-- Back + header -->
    <div class="flex items-start gap-4">
      <button
        @click="router.back()"
        class="mt-0.5 rounded-lg border border-slate-700 p-2 text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
      >
        <ArrowLeft class="h-4 w-4" />
      </button>
      <div class="flex-1">
        <div class="flex items-center gap-3">
          <h1 class="text-xl font-semibold text-white">{{ robot.name }}</h1>
          <span :class="['rounded-md border px-2 py-0.5 text-xs font-medium', statusColor[robot.status]]">
            {{ statusLabel[robot.status] }}
          </span>
        </div>
        <p class="text-sm text-slate-400">{{ robot.model }} · {{ robot.serialNumber }}</p>
      </div>
      <button
        @click="save"
        :disabled="saving"
        class="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 transition-colors disabled:opacity-50"
      >
        <Save class="h-4 w-4" />
        {{ saving ? 'Збереження...' : 'Зберегти' }}
      </button>
    </div>

    <!-- Quick stats -->
    <div class="grid grid-cols-4 gap-3">
      <div class="rounded-lg border border-slate-700/50 bg-slate-800/40 p-3 text-center">
        <p class="text-xs text-slate-400">Батарея</p>
        <p class="mt-1 text-lg font-bold" :class="robot.battery > 50 ? 'text-emerald-400' : robot.battery > 20 ? 'text-amber-400' : 'text-red-400'">
          {{ robot.battery }}%
        </p>
      </div>
      <div class="rounded-lg border border-slate-700/50 bg-slate-800/40 p-3 text-center">
        <p class="text-xs text-slate-400">IP-адреса</p>
        <p class="mt-1 font-mono text-sm font-semibold text-white">{{ robot.ipAddress }}</p>
      </div>
      <div class="rounded-lg border border-slate-700/50 bg-slate-800/40 p-3 text-center">
        <p class="text-xs text-slate-400">Зона</p>
        <p class="mt-1 text-sm font-semibold text-white">{{ robot.zone }}</p>
      </div>
      <div class="rounded-lg border border-slate-700/50 bg-slate-800/40 p-3 text-center">
        <p class="text-xs text-slate-400">Остання активність</p>
        <p class="mt-1 text-sm font-semibold text-white">{{ robot.lastSeen }}</p>
      </div>
    </div>

    <!-- Tabs -->
    <div class="rounded-xl border border-slate-700/50 bg-slate-800/40">
      <div class="flex border-b border-slate-700/50">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          @click="activeTab = tab.id"
          :class="[
            'px-5 py-3.5 text-sm font-medium transition-colors',
            activeTab === tab.id
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-slate-400 hover:text-white'
          ]"
        >
          {{ tab.label }}
        </button>
      </div>

      <div class="p-6">
        <!-- General Tab -->
        <div v-if="activeTab === 'general'" class="space-y-5 max-w-lg">
          <div>
            <label class="mb-1.5 block text-sm font-medium text-slate-300">Назва робота</label>
            <input
              v-model="form.name"
              type="text"
              class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white outline-none focus:border-blue-500"
            />
          </div>
          <div>
            <label class="mb-1.5 block text-sm font-medium text-slate-300">Зона патрулювання</label>
            <select
              v-model="form.zone"
              class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="Зона A">Зона A</option>
              <option value="Зона B">Зона B</option>
              <option value="Зона C">Зона C</option>
            </select>
          </div>
          <div>
            <label class="mb-1.5 block text-sm font-medium text-slate-300">IP-адреса</label>
            <input
              :value="robot.ipAddress"
              type="text"
              disabled
              class="w-full rounded-lg border border-slate-700 bg-slate-800/50 px-3 py-2 font-mono text-sm text-slate-400 outline-none cursor-not-allowed"
            />
          </div>
          <div>
            <label class="mb-1.5 block text-sm font-medium text-slate-300">
              Швидкість пересування — {{ form.patrolSpeed }}%
            </label>
            <input
              type="range" min="0" max="100"
              v-model.number="form.patrolSpeed"
              class="w-full accent-blue-500"
            />
            <div class="mt-1 flex justify-between text-xs text-slate-500">
              <span>Повільно</span><span>Швидко</span>
            </div>
          </div>
          <div>
            <label class="mb-1.5 block text-sm font-medium text-slate-300">
              Чутливість сенсорів — {{ form.sensitivity }}%
            </label>
            <input
              type="range" min="0" max="100"
              v-model.number="form.sensitivity"
              class="w-full accent-blue-500"
            />
            <div class="mt-1 flex justify-between text-xs text-slate-500">
              <span>Низька</span><span>Висока</span>
            </div>
          </div>
        </div>

        <!-- Patrol Tab -->
        <div v-else-if="activeTab === 'patrol'" class="space-y-6 max-w-lg">
          <div>
            <label class="mb-3 block text-sm font-medium text-slate-300">Тип патрулювання</label>
            <div class="grid grid-cols-3 gap-3">
              <label
                v-for="type in ['perimeter', 'zone', 'random']"
                :key="type"
                :class="[
                  'flex cursor-pointer flex-col items-center gap-2 rounded-lg border p-4 text-center transition-colors',
                  form.patrolType === type
                    ? 'border-blue-500 bg-blue-500/10 text-blue-400'
                    : 'border-slate-700 text-slate-400 hover:border-slate-600'
                ]"
              >
                <Bot class="h-6 w-6" />
                <span class="text-xs font-medium">
                  {{ type === 'perimeter' ? 'Периметр' : type === 'zone' ? 'По зоні' : 'Випадковий' }}
                </span>
                <input type="radio" name="patrolType" :value="type" v-model="form.patrolType" class="sr-only" />
              </label>
            </div>
          </div>

          <div class="space-y-4">
            <div class="flex items-center justify-between rounded-lg bg-slate-800 px-4 py-3">
              <div>
                <p class="text-sm font-medium text-slate-200">Нічний режим</p>
                <p class="text-xs text-slate-500">Підвищена чутливість після 22:00</p>
              </div>
              <div class="h-6 w-11 cursor-pointer rounded-full bg-blue-600 relative">
                <div class="absolute right-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow" />
              </div>
            </div>
            <div class="flex items-center justify-between rounded-lg bg-slate-800 px-4 py-3">
              <div>
                <p class="text-sm font-medium text-slate-200">Повернення при низькому заряді</p>
                <p class="text-xs text-slate-500">Автоматично повертається на зарядку</p>
              </div>
              <div class="h-6 w-11 cursor-pointer rounded-full bg-blue-600 relative">
                <div class="absolute right-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow" />
              </div>
            </div>
            <div class="flex items-center justify-between rounded-lg bg-slate-800 px-4 py-3">
              <div>
                <p class="text-sm font-medium text-slate-200">Тривожний сигнал</p>
                <p class="text-xs text-slate-500">Звуковий сигнал при виявленні загрози</p>
              </div>
              <div class="h-6 w-11 cursor-pointer rounded-full bg-slate-600 relative">
                <div class="absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow" />
              </div>
            </div>
          </div>
        </div>

        <!-- Schedule Tab -->
        <div v-else-if="activeTab === 'schedule'" class="space-y-5 max-w-lg">
          <div>
            <label class="mb-3 block text-sm font-medium text-slate-300">Робочі дні</label>
            <div class="flex gap-2">
              <button
                v-for="(day, idx) in dayLabels"
                :key="idx"
                type="button"
                @click="toggleDay(idx)"
                :class="[
                  'h-10 w-10 rounded-lg text-sm font-medium transition-colors',
                  form.schedule?.days.includes(idx)
                    ? 'bg-blue-600 text-white'
                    : 'bg-slate-700 text-slate-400 hover:bg-slate-600'
                ]"
              >
                {{ day }}
              </button>
            </div>
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="mb-1.5 block text-sm font-medium text-slate-300">Початок роботи</label>
              <input
                type="time"
                v-model="form.schedule!.start"
                class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label class="mb-1.5 block text-sm font-medium text-slate-300">Кінець роботи</label>
              <input
                type="time"
                v-model="form.schedule!.end"
                class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white outline-none focus:border-blue-500"
              />
            </div>
          </div>

          <div class="rounded-lg bg-blue-500/10 border border-blue-500/20 p-4">
            <p class="text-xs text-blue-400">
              Робот {{ form.name }} буде активний:
              {{ dayLabels.filter((_, i) => form.schedule?.days.includes(i)).join(', ') }}
              з {{ form.schedule?.start }} до {{ form.schedule?.end }}
            </p>
          </div>
        </div>

        <!-- Sensors Tab -->
        <div v-else-if="activeTab === 'sensors'" class="space-y-3 max-w-lg">
          <div
            v-for="sensor in [
              { key: 'camera'  as const, label: 'Камера спостереження', desc: 'Відеозапис та розпізнавання', icon: Camera },
              { key: 'motion'  as const, label: 'Датчик руху', desc: 'Виявлення рухомих об\'єктів', icon: Radio },
              { key: 'thermal' as const, label: 'Теплова камера', desc: 'Інфрачервоне бачення', icon: Thermometer },
              { key: 'audio'   as const, label: 'Мікрофон', desc: 'Виявлення звукових загроз', icon: Mic },
            ]"
            :key="sensor.key"
            class="flex items-center justify-between rounded-lg bg-slate-800 px-4 py-3.5"
          >
            <div class="flex items-center gap-3">
              <div class="rounded-lg bg-slate-700 p-2">
                <component :is="sensor.icon" class="h-4 w-4 text-slate-300" />
              </div>
              <div>
                <p class="text-sm font-medium text-slate-200">{{ sensor.label }}</p>
                <p class="text-xs text-slate-500">{{ sensor.desc }}</p>
              </div>
            </div>
            <div
              :class="['h-6 w-11 cursor-pointer rounded-full relative transition-colors', form.sensors?.[sensor.key] ? 'bg-blue-600' : 'bg-slate-600']"
              @click="form.sensors && (form.sensors[sensor.key] = !form.sensors[sensor.key])"
            >
              <div
                :class="['absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all', form.sensors?.[sensor.key] ? 'right-0.5' : 'left-0.5']"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- Robot not found -->
  <div v-else class="flex flex-col items-center justify-center py-20 text-slate-400">
    <Bot class="h-12 w-12 mb-4 opacity-40" />
    <p class="text-lg font-medium text-white">Робота не знайдено</p>
    <p class="text-sm mt-1">Перевірте ідентифікатор або поверніться до списку</p>
    <RouterLink to="/robots" class="mt-4 text-blue-400 hover:underline text-sm">← Повернутись до роботів</RouterLink>
  </div>
</template>
