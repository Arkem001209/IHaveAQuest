import { ref } from 'vue'

/** Runs one request at a time and keeps what went wrong, for the screen to show. */
export function useMove() {
  const busy = ref(false)
  const problem = ref('')

  async function run<T>(request: () => Promise<T>): Promise<T | undefined> {
    if (busy.value) return undefined
    busy.value = true
    problem.value = ''
    try {
      return await request()
    } catch (error) {
      problem.value = error instanceof Error ? error.message : 'Something went wrong.'
      return undefined
    } finally {
      busy.value = false
    }
  }

  return { busy, problem, run }
}
