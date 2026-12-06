import { createRouter, createWebHistory } from 'vue-router'
import authRoutes from '@/modules/auth/routes'
import invitationsRoutes from '@/modules/invitations/routes'
import projectsRoutes from '@/modules/projects/routes'
import teamsRoutes from '@/modules/teams/routes'

// Каждый модуль отдаёт свой массив маршрутов, здесь они только собираются.
const router = createRouter({
  history: createWebHistory(),
  routes: [
    ...authRoutes,
    ...invitationsRoutes,
    ...projectsRoutes,
    ...teamsRoutes,
    { path: '/:pathMatch(.*)*', redirect: '/login' },
  ],
})



export default router
