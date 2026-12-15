export default [{
    path: '/profile',
    component: () =>
        import ('@/layouts/AppLayout.vue'),
    children: [{
        path: '',
        name: 'profile',
        component: () =>
            import ('./views/ProfileView.vue'),
        meta: { public: true } // <-- временно, чтобы обойти вход
    }]
}]