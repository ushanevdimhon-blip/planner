export default [
  {
    path: '/schedule',
    component: () => import('@/layouts/AppLayout.vue'),
    children: [
      { path: '', name: 'schedule', component: () => import('./views/ScheduleView.vue') },
    ],
  },
]
