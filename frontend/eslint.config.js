import { defineConfigWithVueTs, vueTsConfigs } from '@vue/eslint-config-typescript'
import prettier from 'eslint-config-prettier/flat'
import vue from 'eslint-plugin-vue'

export default defineConfigWithVueTs(
  { ignores: ['dist/**', 'dev-dist/**', 'playwright-report/**', 'test-results/**'] },
  vue.configs['flat/recommended'],
  vueTsConfigs.recommended,
  // An optional prop's type already says that it can be left out.
  { rules: { 'vue/require-default-prop': 'off' } },
  prettier,
)
