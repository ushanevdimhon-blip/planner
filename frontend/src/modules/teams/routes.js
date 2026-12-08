export default [
    // Создание команды (внутри проекта)
    {
        path: '/projects/:projectId/teams/new',
        component: () =>
            import ('@/layouts/AppLayout.vue'),
        children: [
            { path: '', name: 'team-create', component: () =>
                    import ('./views/TeamFormView.vue') },
        ],
    },
    // Редактирование команды
    {
        path: '/teams/:id(\\d+)/edit',
        component: () =>
            import ('@/layouts/AppLayout.vue'),
        children: [
            { path: '', name: 'team-edit', component: () =>
                    import ('./views/TeamFormView.vue') },
        ],
    },
]