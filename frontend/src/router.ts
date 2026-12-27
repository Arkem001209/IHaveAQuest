import { createRouter, createWebHistory, type RouterHistory } from 'vue-router'

import { useSession } from './stores/session'

declare module 'vue-router' {
  interface RouteMeta {
    /** Can be opened without signing in. */
    open?: boolean
  }
}

const questId = {
  props: (route: { params: { id?: unknown } }) => ({ id: Number(route.params.id) }),
}

export function makeRouter(history: RouterHistory = createWebHistory()) {
  const router = createRouter({
    history,
    scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
    routes: [
      // The map library is large, so it loads only with the screens that use it.
      { path: '/', component: () => import('./views/MapView.vue') },
      { path: '/list', component: () => import('./views/ListView.vue') },
      { path: '/scores', component: () => import('./views/ScoresView.vue') },
      { path: '/invite', component: () => import('./views/InviteView.vue') },
      {
        path: '/new',
        component: () => import('./views/QuestFormView.vue'),
        props: (route) => ({ mode: 'new', id: Number(route.query.again) || undefined }),
      },
      {
        path: '/quests/:id(\\d+)',
        children: [
          { path: '', component: () => import('./views/QuestView.vue'), ...questId },
          {
            path: 'edit',
            component: () => import('./views/QuestFormView.vue'),
            props: (route) => ({ mode: 'edit', id: Number(route.params.id) }),
          },
          {
            path: 'change',
            component: () => import('./views/QuestFormView.vue'),
            props: (route) => ({ mode: 'change', id: Number(route.params.id) }),
          },
          { path: 'reply', component: () => import('./views/ReplyView.vue'), ...questId },
          {
            path: 'decline',
            component: () => import('./views/RefuseView.vue'),
            props: (route) => ({ id: Number(route.params.id), handBack: false }),
          },
          {
            path: 'hand-back',
            component: () => import('./views/RefuseView.vue'),
            props: (route) => ({ id: Number(route.params.id), handBack: true }),
          },
          { path: 'done', component: () => import('./views/DoneView.vue'), ...questId },
          { path: 'thanks', component: () => import('./views/ThanksView.vue'), ...questId },
        ],
      },
      { path: '/sign-in', component: () => import('./views/SignInView.vue'), meta: { open: true } },
      { path: '/join', component: () => import('./views/JoinView.vue'), meta: { open: true } },
      { path: '/setup', component: () => import('./views/SetupView.vue'), meta: { open: true } },
      { path: '/:rest(.*)', redirect: '/' },
    ],
  })

  router.beforeEach((to) => {
    const signedIn = useSession().me !== null
    if (!signedIn && !to.meta.open) return '/sign-in'
    if (signedIn && to.meta.open) return '/'
  })

  return router
}
