// Все страницы проектов открываются внутри AppLayout (шапка с навигацией).
export default [
  { path: '/', redirect: '/projects' },
  {
    path: '/projects',
    component: () => import('@/layouts/AppLayout.vue'),
    children: [
      { path: '', name: 'projects', component: () => import('./views/HubView.vue') },
      { path: 'new', name: 'project-create', component: () => import('./views/ProjectFormView.vue') },
      { path: ':id(\\d+)', name: 'project', component: () => import('./views/ProjectView.vue') },
      { path: ':id(\\d+)/edit', name: 'project-edit', component: () => import('./views/ProjectFormView.vue') },
      { path: ':id(\\d+)/teams', name: 'project-teams', component: () => import('./views/ProjectTeamsView.vue') },
    ],
  },
]
