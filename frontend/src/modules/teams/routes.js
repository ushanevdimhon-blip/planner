export default [
    {
        path: '/projects/:projectId/teams/new',
        component: () =>
            import('@/layouts/AppLayout.vue'),
        children: [
            {
                path: '',
                name: 'team-create',
                component: () =>
                    import('./views/TeamFormView.vue')
            },
        ],
    },
    {
        path: '/teams/:id(\\d+)/edit',
        component: () =>
            import('@/layouts/AppLayout.vue'),
        children: [
            {
                path: '',
                name: 'team-edit',
                component: () =>
                    import('./views/TeamFormView.vue')
            },
        ],
    },

    // Редактирование задачи
    {
        path: '/tasks/:taskId(\\d+)/edit',
        component: () =>
            import('@/layouts/AppLayout.vue'),
        children: [
            {
                path: '',
                name: 'task-edit',
                component: () =>
                    import('@/modules/backlog/views/TaskFormView.vue')
            },
        ],
    },

    // Рабочая область команды
    {
        path: '/teams/:id(\\d+)',
        component: () =>
            import ('@/layouts/AppLayout.vue'),
        beforeEnter: (to, from, next) => {
            if (canAccessTeam(to.params.id)) next()
            else {
                alert('У вас нет доступа к этой команде!')
                next('/projects')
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
            import('@/layouts/AppLayout.vue'),
        children: [
            {
                path: '',
                name: 'team',
                component: () =>
                    import('./views/TeamWorkspaceView.vue'),
                children: [
                    {
                        path: '',
                        redirect: to => ({
                            name: 'team-overview',
                            params: { id: to.params.id }
                        })
                    },

                    // Обзор команды
                    {
                        path: 'overview',
                        name: 'team-overview',
                        component: () =>
                            import('./views/TeamOverviewView.vue')
                    },

                    // Бэклог
                    {
                        path: 'backlog',
                        name: 'team-backlog',
                        component: () =>
                            import('@/modules/backlog/views/BacklogView.vue')
                    },

                    // Создание задачи
                    {
                        path: 'tasks/new',
                        name: 'task-create',
                        component: () =>
                            import('@/modules/backlog/views/TaskFormView.vue')
                    },
                    
                    // Карточка задачи
                    {
                        path: 'tasks/:taskId(\\d+)',
                        name: 'task-card',
                        component: () =>
                        import('@/modules/backlog/views/TaskCardView.vue')
                    },
                    
                    // Канбан
                    {
                        path: 'kanban',
                        name: 'team-kanban',
                        component: () =>
                            import('@/modules/kanban/views/KanbanView.vue')
                    },

                    // Протоколы
                    {
                        path: 'protocols',
                        name: 'team-protocols',
                        component: () =>
                            import('@/modules/protocols/views/ProtocolListView.vue')
                    },
                    {
                        path: 'protocols/new',
                        name: 'team-protocol-new',
                        component: () =>
                            import('@/modules/protocols/views/ProtocolView.vue')
                    },
                    {
                        path: 'protocols/:protocolId',
                        name: 'team-protocol',
                        component: () =>
                            import('@/modules/protocols/views/ProtocolView.vue')
                    },
                ],
            },
        ],
    },
]