const canAccessTeam = (teamId) => {
    if (teamId === '3' || teamId === 3) return false
    return true
}

export default [{
        path: '/projects/:projectId/teams/new',
        component: () =>
            import ('@/layouts/AppLayout.vue'),
        meta: { public: true }, // ВРЕМЕННО: обход входа
        children: [
            { path: '', name: 'team-create', component: () =>
                    import ('./views/TeamFormView.vue') },
        ],
    },
    {
        path: '/teams/:id(\\d+)/edit',
        component: () =>
            import ('@/layouts/AppLayout.vue'),
        meta: { public: true }, // ВРЕМЕННО: обход входа
        children: [
            { path: '', name: 'team-edit', component: () =>
                    import ('./views/TeamFormView.vue') },
        ],
    },
    {
        path: '/teams/:id(\\d+)',
        component: () =>
            import ('@/layouts/AppLayout.vue'),
        meta: { public: true }, // ВРЕМЕННО: обход входа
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
                        import ('./views/PlaceholderView.vue') },

                // Протоколы
                {
                    path: 'protocols',
                    name: 'team-protocols',
                    component: () =>
                        import ('@/modules/protocols/views/ProtocolListView.vue')
                },
                {
                    path: 'protocols/new',
                    name: 'team-protocol-new',
                    component: () =>
                        import ('@/modules/protocols/views/ProtocolView.vue')
                },
                {
                    path: 'protocols/:protocolId',
                    name: 'team-protocol',
                    component: () =>
                        import ('@/modules/protocols/views/ProtocolView.vue')
                },
            ],
        }, ],
    },
]