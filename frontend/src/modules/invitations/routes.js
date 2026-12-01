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
export default [{
        path: '/invite/:token/register',
        name: 'invite-register',
        component: () =>
            import ('./views/RegisterView.vue'),
        meta: { public: true }, //страница доступна без авторизации
    },
    {
        path: '/team/invite',
        name: 'team-invite',
        component: () =>
            import ('./views/TeamInviteView.vue'),
        // Мы НЕ ставим meta: { public: true }, потому что эту страницу 
        // должен видеть только авторизованный пользователь (Админ/Тимлид)
    },
]
