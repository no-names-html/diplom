<script setup lang="ts">
import { ref } from 'vue'
import { Bot, Plus, Search, Zap, Wifi, WifiOff, Settings, X, Trash2, AlertTriangle } from '@lucide/vue'
import { useRobotsStore } from '@/stores/robots'
import type { Robot, RobotStatus } from '@/stores/robots'

const robotsStore = useRobotsStore()
const showAddPanel = ref(false)
const searchQuery = ref('')
const filterStatus = ref<RobotStatus | 'all'>('all')
const robotToDelete = ref<Robot | null>(null)
const isAdding = ref(false)
const isDeleting = ref(false)

const statusColor: Record<string, string> = {
  patrol:   'bg-blue-500/10 text-blue-400 border-blue-500/30',
  alert:    'bg-red-500/10 text-red-400 border-red-500/30',
  charging: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
  online:   'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  offline:  'bg-slate-500/10 text-slate-400 border-slate-500/30',
}
const statusLabel: Record<string, string> = {
  patrol: 'Патрулює', alert: 'Тривога!', charging: 'Заряджається', online: 'Онлайн', offline: 'Офлайн',
}
const statusDot: Record<string, string> = {
  patrol: 'bg-blue-500', alert: 'bg-red-500 animate-pulse',
  charging: 'bg-amber-500', online: 'bg-emerald-500', offline: 'bg-slate-500',
}

const filters: { value: RobotStatus | 'all'; label: string }[] = [
  { value: 'all', label: 'Всі' },
  { value: 'patrol', label: 'Патрулюють' },
  { value: 'online', label: 'Онлайн' },
  { value: 'alert', label: 'Тривога' },
  { value: 'charging', label: 'Заряджаються' },
  { value: 'offline', label: 'Офлайн' },
]

// New robot form
const newRobot = ref({ name: '', ip: '', model: 'GuardBot X200', protocol: 'TCP', authKey: '' })
const models = ['GuardBot X100', 'GuardBot X200', 'GuardBot X300']
const protocols = ['TCP', 'UDP', 'WebSocket', 'MQTT']

async function submitAdd() {
  if (!newRobot.value.name.trim() || !newRobot.value.ip.trim()) return
  isAdding.value = true
  try {
    await robotsStore.addRobot(newRobot.value.name.trim(), newRobot.value.ip.trim(), newRobot.value.model, newRobot.value.authKey.trim())
    newRobot.value = { name: '', ip: '', model: 'GuardBot X200', protocol: 'TCP', authKey: '' }
    showAddPanel.value = false
  } finally {
    isAdding.value = false
  }
}

async function confirmDelete() {
  if (!robotToDelete.value) return
  isDeleting.value = true
  try {
    await robotsStore.removeRobot(robotToDelete.value.id)
    robotToDelete.value = null
  } finally {
    isDeleting.value = false
  }
}
</script>

<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-semibold text-white">Роботи</h1>
        <p class="text-sm text-slate-400">Управління підключеними роботами-охоронцями</p>
      </div>
      <button
        @click="showAddPanel = true"
        class="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 transition-colors"
      >
        <Plus class="h-4 w-4" />
        Підключити робота
      </button>
    </div>

    <!-- Filters & search -->
    <div class="flex items-center gap-3">
      <div class="flex items-center gap-2 rounded-lg bg-slate-800 px-3 py-2">
        <Search class="h-4 w-4 text-slate-400" />
        <input
          v-model="searchQuery"
          type="text"
          placeholder="Пошук за назвою або IP..."
          class="w-52 bg-transparent text-sm text-slate-300 placeholder-slate-500 outline-none"
        />
      </div>
      <div class="flex items-center gap-1">
        <button
          v-for="f in filters"
          :key="f.value"
          @click="filterStatus = f.value"
          :class="[
            'rounded-md px-3 py-1.5 text-xs font-medium transition-colors',
            filterStatus === f.value
              ? 'bg-slate-700 text-white'
              : 'text-slate-400 hover:text-white'
          ]"
        >
          {{ f.label }}
        </button>
      </div>
    </div>

    <!-- Robot grid -->
    <div class="grid grid-cols-3 gap-4">
      <div
        v-for="robot in robotsStore.robots.filter(r =>
          (filterStatus === 'all' || r.status === filterStatus) &&
          (r.name.toLowerCase().includes(searchQuery.toLowerCase()) || r.ipAddress.includes(searchQuery))
        )"
        :key="robot.id"
        class="group rounded-xl border border-slate-700/50 bg-slate-800/40 p-5 hover:border-slate-600/50 transition-colors"
      >
        <!-- Top row -->
        <div class="flex items-start justify-between">
          <div class="flex h-11 w-11 items-center justify-center rounded-xl bg-slate-700">
            <Bot class="h-6 w-6 text-slate-300" />
          </div>
          <span :class="['flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-medium', statusColor[robot.status]]">
            <span class="h-1.5 w-1.5 rounded-full" :class="statusDot[robot.status]" />
            {{ statusLabel[robot.status] }}
          </span>
        </div>

        <!-- Name & model -->
        <div class="mt-3">
          <h3 class="font-semibold text-white">{{ robot.name }}</h3>
          <p class="text-xs text-slate-400">{{ robot.model }} · {{ robot.serialNumber }}</p>
        </div>

        <!-- Battery bar -->
        <div class="mt-4">
          <div class="mb-1 flex items-center justify-between text-xs text-slate-400">
            <div class="flex items-center gap-1">
              <Zap class="h-3 w-3" />
              Батарея
            </div>
            <span :class="robot.battery > 50 ? 'text-emerald-400' : robot.battery > 20 ? 'text-amber-400' : 'text-red-400'">
              {{ robot.battery }}%
            </span>
          </div>
          <div class="h-1.5 rounded-full bg-slate-700">
            <div
              class="h-1.5 rounded-full transition-all"
              :class="robot.battery > 50 ? 'bg-emerald-500' : robot.battery > 20 ? 'bg-amber-500' : 'bg-red-500'"
              :style="{ width: `${robot.battery}%` }"
            />
          </div>
        </div>

        <!-- Details -->
        <div class="mt-4 space-y-1.5">
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">IP-адреса</span>
            <span class="font-mono text-slate-300">{{ robot.ipAddress }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Зона</span>
            <span class="text-slate-300">{{ robot.zone }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Остання активність</span>
            <span class="text-slate-300">{{ robot.lastSeen }}</span>
          </div>
        </div>

        <!-- Sensors row -->
        <div class="mt-4 flex items-center gap-2">
          <span v-if="robot.sensors.camera" class="rounded bg-slate-700 px-1.5 py-0.5 text-xs text-slate-300">Камера</span>
          <span v-if="robot.sensors.motion" class="rounded bg-slate-700 px-1.5 py-0.5 text-xs text-slate-300">Рух</span>
          <span v-if="robot.sensors.thermal" class="rounded bg-slate-700 px-1.5 py-0.5 text-xs text-slate-300">Тепло</span>
          <span v-if="robot.sensors.audio" class="rounded bg-slate-700 px-1.5 py-0.5 text-xs text-slate-300">Аудіо</span>
        </div>

        <!-- Actions -->
        <div class="mt-4 flex items-center gap-2">
          <div class="flex items-center gap-1.5 text-xs" :class="robot.status === 'offline' ? 'text-slate-500' : 'text-emerald-400'">
            <component :is="robot.status === 'offline' ? WifiOff : Wifi" class="h-3.5 w-3.5" />
            {{ robot.status === 'offline' ? 'Відключено' : 'Підключено' }}
          </div>
          <RouterLink
            :to="`/robots/${robot.id}/settings`"
            class="ml-auto flex items-center gap-1.5 rounded-lg bg-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-600 hover:text-white transition-colors"
          >
            <Settings class="h-3.5 w-3.5" />
            Налаштування
          </RouterLink>
          <button
            @click="robotToDelete = robot"
            class="flex items-center gap-1.5 rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-1.5 text-xs text-red-400 hover:bg-red-500/20 transition-colors"
          >
            <Trash2 class="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>

    <!-- Add Robot slide-in panel -->
    <Transition name="slide">
      <div v-if="showAddPanel" class="fixed inset-0 z-50 flex justify-end">
        <!-- Backdrop -->
        <div class="absolute inset-0 bg-black/50 backdrop-blur-sm" @click="showAddPanel = false" />
        <!-- Panel -->
        <div class="relative z-10 flex w-96 flex-col bg-slate-900 border-l border-slate-700/50 shadow-2xl">
          <div class="flex items-center justify-between border-b border-slate-700/50 px-6 py-4">
            <div>
              <h2 class="font-semibold text-white">Підключити робота</h2>
              <p class="text-xs text-slate-400">Додати нового робота-охоронця</p>
            </div>
            <button @click="showAddPanel = false" class="rounded-lg p-1.5 text-slate-400 hover:text-white hover:bg-slate-800">
              <X class="h-5 w-5" />
            </button>
          </div>

          <div class="flex-1 overflow-y-auto px-6 py-5 space-y-5">
            <div>
              <label class="mb-1.5 block text-xs font-medium text-slate-300">Назва робота</label>
              <input
                v-model="newRobot.name"
                type="text"
                placeholder="напр. Theta"
                class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label class="mb-1.5 block text-xs font-medium text-slate-300">IP-адреса</label>
              <input
                v-model="newRobot.ip"
                type="text"
                placeholder="192.168.1.XXX"
                class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm font-mono text-white placeholder-slate-500 outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label class="mb-1.5 block text-xs font-medium text-slate-300">Модель</label>
              <select
                v-model="newRobot.model"
                class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white outline-none focus:border-blue-500"
              >
                <option v-for="m in models" :key="m" :value="m">{{ m }}</option>
              </select>
            </div>

            <div>
              <label class="mb-1.5 block text-xs font-medium text-slate-300">Протокол зв'язку</label>
              <select
                v-model="newRobot.protocol"
                class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white outline-none focus:border-blue-500"
              >
                <option v-for="p in protocols" :key="p" :value="p">{{ p }}</option>
              </select>
            </div>

            <div>
              <label class="mb-1.5 block text-xs font-medium text-slate-300">Ключ автентифікації</label>
              <input
                v-model="newRobot.authKey"
                type="password"
                placeholder="••••••••••••••••"
                class="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-blue-500"
              />
              <p class="mt-1 text-xs text-slate-500">Знаходиться на корпусі робота або в документації</p>
            </div>

            <!-- Connection test -->
            <div class="rounded-lg bg-slate-800 p-4">
              <p class="text-xs font-medium text-slate-300">Перевірка з'єднання</p>
              <div class="mt-3 space-y-2">
                <div class="flex items-center gap-2 text-xs">
                  <span class="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                  <span class="text-slate-400">Мережа доступна</span>
                </div>
                <div class="flex items-center gap-2 text-xs">
                  <span class="h-1.5 w-1.5 rounded-full bg-slate-600" />
                  <span class="text-slate-500">Очікування підключення...</span>
                </div>
              </div>
            </div>
          </div>

          <div class="border-t border-slate-700/50 px-6 py-4 flex gap-3">
            <button
              @click="showAddPanel = false"
              class="flex-1 rounded-lg border border-slate-700 py-2 text-sm text-slate-300 hover:bg-slate-800 transition-colors"
            >
              Скасувати
            </button>
            <button
              @click="submitAdd"
              :disabled="isAdding || !newRobot.name.trim() || !newRobot.ip.trim()"
              class="flex-1 rounded-lg bg-blue-600 py-2 text-sm font-medium text-white hover:bg-blue-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {{ isAdding ? 'Підключення...' : 'Підключити' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- Confirm delete modal -->
    <Teleport to="body">
      <Transition name="fade">
        <div v-if="robotToDelete" class="fixed inset-0 z-[60] flex items-center justify-center">
          <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" @click="robotToDelete = null" />
          <div class="relative z-10 w-full max-w-sm rounded-xl border border-slate-700 bg-slate-900 p-6 shadow-2xl mx-4">
            <div class="flex items-start gap-4">
              <div class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-red-500/10">
                <AlertTriangle class="h-5 w-5 text-red-400" />
              </div>
              <div>
                <h3 class="font-semibold text-white">Відключити робота?</h3>
                <p class="mt-1.5 text-sm text-slate-400">
                  Робот <span class="font-medium text-white">{{ robotToDelete.name }}</span>
                  отримає команду повернутись на зарядну станцію і буде видалений із системи.
                </p>
              </div>
            </div>
            <div class="mt-5 flex justify-end gap-3">
              <button
                @click="robotToDelete = null"
                class="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800 transition-colors"
              >
                Скасувати
              </button>
              <button
                @click="confirmDelete"
                :disabled="isDeleting"
                class="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 transition-colors disabled:opacity-50"
              >
                {{ isDeleting ? 'Відключення...' : 'Відключити' }}
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.slide-enter-active,
.slide-leave-active {
  transition: all 0.25s ease;
}
.slide-enter-from .slide-leave-to {
  opacity: 0;
}
.slide-enter-from > div:last-child,
.slide-leave-to > div:last-child {
  transform: translateX(100%);
}
</style>
