import { ref } from 'vue'

const STORAGE_KEY = 'theme'

const storedTheme = localStorage.getItem(STORAGE_KEY)
const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
const theme = ref(storedTheme ?? (prefersDark ? 'dark' : 'light'))

const applyTheme = () => {
  document.documentElement.dataset.theme = theme.value
}

// Applied at import time so the first paint already uses the right theme
applyTheme()

export function useTheme() {
  const toggleTheme = () => {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    localStorage.setItem(STORAGE_KEY, theme.value)
    applyTheme()
  }

  return { theme, toggleTheme }
}
