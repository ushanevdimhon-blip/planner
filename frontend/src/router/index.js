import { createRouter, createWebHistory } from 'vue-router'
import authRoutes from '@/modules/auth/routes'
import invitationsRoutes from '@/modules/invitations/routes'
import projectsRoutes from '@/modules/projects/routes'
import teamsRoutes from '@/modules/teams/routes'
import scheduleRoutes from '@/modules/schedule/routes'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    ...authRoutes,
    ...invitationsRoutes,
    ...projectsRoutes,
    ...teamsRoutes,
    ...scheduleRoutes,
    { path: '/:pathMatch(.*)*', redirect: '/login' },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  // Страницы без meta.public (проекты, расписание, команды) только для вошедших
  if (!to.meta.public && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
})

export default router
