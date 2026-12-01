export default [
  {
    path: '/invite/:token/register',
    name: 'invite-register',
    component: () => import('./views/RegisterView.vue'),
    meta: { public: true }, // страница доступна без авторизации
  },
  {
    path: '/invite/:token',
    name: 'invite-accept',
    component: () => import('./views/AcceptInviteView.vue'),
    meta: { public: true },
  },
  {
    path: '/team/invite',
    name: 'team-invite',
    component: () => import('./views/TeamInviteView.vue'),
    // Без meta.public: страницу видит только авторизованный пользователь
    // (организатор / куратор / тимлид)
  },
]