export default [
  {
    path: '/teams/:id(\\d+)',
    component: () => import('@/layouts/AppLayout.vue'),
    children: [
      { path: '', name: 'team', component: () => import('./views/TeamWorkspaceView.vue') },
    ],
  },
]
