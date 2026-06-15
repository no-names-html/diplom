<script setup lang="ts">
import { useNotificationsStore } from '@/stores/notifications'
import { useRobotsStore } from '@/stores/robots'
import {
  LayoutDashboard, Bot, Map, GitBranch, Activity,
  ShieldCheck, User, LogOut,
} from '@lucide/vue'

const notifStore = useNotificationsStore()
const robotsStore = useRobotsStore()

const navItems = [
  { path: '/dashboard', label: 'Дашборд', icon: LayoutDashboard },
  { path: '/robots', label: 'Роботи', icon: Bot },
  { path: '/map', label: 'Карта приміщення', icon: Map },
  { path: '/distribution', label: 'Розподіл роботи', icon: GitBranch },
  { path: '/monitoring', label: 'Моніторинг', icon: Activity },
]
</script>

<template>
  <aside class="flex w-60 flex-shrink-0 flex-col bg-slate-900 border-r border-slate-700/50">
    <!-- Logo -->
    <div class="flex items-center gap-3 border-b border-slate-700/50 px-5 py-4">
      <div class="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600">
        <ShieldCheck class="h-5 w-5 text-white" />
      </div>
      <div>
        <p class="text-sm font-semibold text-white">GuardBot</p>
        <p class="text-xs text-slate-400">Control Center</p>
      </div>
    </div>

    <!-- System status bar -->
    <div class="mx-3 mt-3 rounded-lg bg-slate-800/60 px-3 py-2">
      <div class="flex items-center justify-between text-xs text-slate-400">
        <span>Активних роботів</span>
        <span class="font-semibold text-emerald-400">{{ robotsStore.onlineCount }}/{{ robotsStore.robots.length }}</span>
      </div>
      <div class="mt-1.5 h-1 w-full rounded-full bg-slate-700">
        <div
          class="h-1 rounded-full bg-emerald-500 transition-all"
          :style="{ width: `${(robotsStore.onlineCount / robotsStore.robots.length) * 100}%` }"
        />
      </div>
    </div>

    <!-- Nav -->
    <nav class="flex-1 space-y-0.5 px-3 py-3">
      <RouterLink
        v-for="item in navItems"
        :key="item.path"
        :to="item.path"
        class="group flex items-center gap-3 rounded-lg px-3 py-2.5 text-slate-400 transition-colors hover:bg-slate-800 hover:text-white"
        active-class="bg-slate-800 text-white"
      >
        <component :is="item.icon" class="h-4.5 w-4.5 flex-shrink-0" />
        <span class="text-sm font-medium">{{ item.label }}</span>
        <span
          v-if="item.path === '/monitoring' && notifStore.unreadCount > 0"
          class="ml-auto flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-xs font-bold text-white"
        >
          {{ notifStore.unreadCount }}
        </span>
        <span
          v-if="item.path === '/robots' && robotsStore.alertCount > 0"
          class="ml-auto flex h-5 w-5 items-center justify-center rounded-full bg-amber-500 text-xs font-bold text-white"
        >
          {{ robotsStore.alertCount }}
        </span>
      </RouterLink>
    </nav>

    <!-- User profile -->
    <div class="border-t border-slate-700/50 px-3 py-3">
      <div class="flex items-center gap-3 rounded-lg px-3 py-2">
        <div class="flex h-8 w-8 items-center justify-center rounded-full bg-blue-500/20">
          <User class="h-4 w-4 text-blue-400" />
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-sm font-medium text-white truncate">Адміністратор</p>
          <p class="text-xs text-slate-500 truncate">System Manager</p>
        </div>
        <LogOut class="h-4 w-4 cursor-pointer text-slate-500 hover:text-white transition-colors" />
      </div>
    </div>
  </aside>
</template>
