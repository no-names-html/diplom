import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '@/components/layout/AppLayout.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      component: AppLayout,
      redirect: '/dashboard',
      children: [
        {
          path: 'dashboard',
          name: 'dashboard',
          component: () => import('@/views/DashboardView.vue'),
        },
        {
          path: 'robots',
          name: 'robots',
          component: () => import('@/views/RobotsView.vue'),
        },
        {
          path: 'robots/:id/settings',
          name: 'robot-settings',
          component: () => import('@/views/RobotSettingsView.vue'),
        },
        {
          path: 'map',
          name: 'map',
          component: () => import('@/views/MapEditorView.vue'),
        },
        {
          path: 'distribution',
          name: 'distribution',
          component: () => import('@/views/DistributionView.vue'),
        },
        {
          path: 'monitoring',
          name: 'monitoring',
          component: () => import('@/views/MonitoringView.vue'),
        },
      ],
    },
  ],
})

export default router
