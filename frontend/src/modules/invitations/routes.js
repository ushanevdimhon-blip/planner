export default [
  {
    path: '/invite/:token/register',
    name: 'invite-register',
    component: () => import('./views/RegisterView.vue'),
    meta: { public: true },
  },

  {
    path: '/invite/:token',
    name: 'invite-accept',
    component: () => import('./views/AcceptInviteView.vue'),
    meta: { public: true },
  },

]
