export default [{
  path: '/notifications',
  component: () => import('@/layouts/AppLayout.vue'),
  children: [{ path: '', name: 'notifications', component: () => import('./views/NotificationsView.vue') }],
}]
