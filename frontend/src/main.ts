import '@fontsource/jersey-15/latin-400.css'
import '@fontsource/rubik/latin-400.css'
import '@fontsource/rubik/latin-500.css'
import '@fontsource/rubik/latin-600.css'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'
import { makeRouter } from './router'
import './style.css'

createApp(App).use(createPinia()).use(makeRouter()).mount('#app')
