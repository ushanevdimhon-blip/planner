// Имитация проверки доступа (в реальности тут будет запрос к API)
const canAccessTeam = (teamId) => {
    // Для теста: пускаем в команды 1 и 2, а в 3 — запрещаем (как будто она чужая)
    if (teamId === '3' || teamId === 3) {
        return false
    }
    return true
}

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
    // РАБОЧАЯ ОБЛАСТЬ (с проверкой доступа)
    {
        path: '/teams/:id(\\d+)',
        component: () =>
            import ('@/layouts/AppLayout.vue'),

        // ВОТ ЗДЕСЬ ПОДКЛЮЧАЕТСЯ ПРОВЕРКА ДОСТУПА
        beforeEnter: (to, from, next) => {
            if (canAccessTeam(to.params.id)) {
                next() // Доступ разрешен, заходим
            } else {
                alert('У вас нет доступа к этой команде!') // Имитация ошибки
                next('/projects') // Выкидываем обратно на страницу проектов
            }
        },

        children: [{
            path: '',
            name: 'team',
            component: () =>
                import ('./views/TeamWorkspaceView.vue'),
            children: [
                { path: '', redirect: to => ({ name: 'team-overview', params: { id: to.params.id } }) },
                { path: 'overview', name: 'team-overview', component: () =>
                        import ('./views/TeamOverviewView.vue') },
                { path: 'backlog', name: 'team-backlog', component: () =>
                        import ('./views/PlaceholderView.vue') },
                { path: 'kanban', name: 'team-kanban', component: () =>
                        import ('@/modules/kanban/views/KanbanView.vue') },
                { path: 'protocols', name: 'team-protocols', component: () =>
                        import ('./views/PlaceholderView.vue') }
            ]
        }, ],
    },
]