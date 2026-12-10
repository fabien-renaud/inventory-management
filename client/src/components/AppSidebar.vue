<template>
  <div class="sidebar-shell">
    <button
      v-if="isMobile"
      ref="menuButton"
      type="button"
      class="menu-button"
      :aria-label="t('sidebar.openMenu')"
      :aria-expanded="isDrawerOpen"
      aria-controls="app-sidebar"
      @click="openDrawer"
    >
      <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>
    </button>

    <div v-if="isMobile && isDrawerOpen" class="backdrop" @click="closeDrawer"></div>

    <aside
      id="app-sidebar"
      class="sidebar"
      :class="{ collapsed: isCollapsed, open: isDrawerOpen }"
    >
      <div class="sidebar-header">
        <div class="brand" :title="isCollapsed ? t('nav.companyName') : undefined">
          <span class="brand-mark">
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3zM4 7.5l8 4.5 8-4.5M12 12v9" /></svg>
          </span>
          <span v-if="!isCollapsed" class="brand-text">
            <span class="brand-name">{{ t('nav.companyName') }}</span>
            <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
          </span>
        </div>
        <button
          type="button"
          class="header-button"
          :aria-label="headerButtonLabel"
          :title="headerButtonLabel"
          @click="isMobile ? closeDrawer() : toggleCollapsed()"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path v-if="isMobile" d="M6 6l12 12M18 6L6 18" />
            <path v-else-if="isCollapsed" d="M9 6l6 6-6 6" />
            <path v-else d="M15 6l-6 6 6 6" />
          </svg>
        </button>
      </div>

      <nav ref="navigation" class="sidebar-nav" :aria-label="t('sidebar.navigation')">
        <router-link
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="nav-link"
          :active-class="link.to === '/' ? '' : 'is-active'"
          exact-active-class="is-active"
          :title="isCollapsed ? t(link.labelKey) : undefined"
          :aria-label="isCollapsed ? t(link.labelKey) : undefined"
          @click="isDrawerOpen = false"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="link.icon" /></svg>
          <span v-if="!isCollapsed">{{ t(link.labelKey) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <button
          type="button"
          class="theme-button"
          :aria-label="themeLabel"
          :title="themeLabel"
          @click="toggleTheme"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path v-if="theme === 'dark'" d="M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M19 5l-1.5 1.5M6.5 17.5L5 19" />
            <path v-else d="M20 14.5A8 8 0 019.5 4a8 8 0 1010.5 10.5z" />
          </svg>
          <span v-if="!isCollapsed">{{ themeLabel }}</span>
        </button>
        <LanguageSwitcher :collapsed="isCollapsed" />
        <ProfileMenu
          :collapsed="isCollapsed"
          @show-profile-details="openFromMenu('show-profile-details')"
          @show-tasks="openFromMenu('show-tasks')"
        />
      </div>
    </aside>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from '../composables/useI18n'
import { useTheme } from '../composables/useTheme'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

const STORAGE_KEY = 'sidebar-collapsed'

const links = [
  { to: '/', labelKey: 'nav.overview', icon: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z' },
  { to: '/inventory', labelKey: 'nav.inventory', icon: 'M3 4h18v5H3zM5 9v11h14V9M10 13h4' },
  { to: '/orders', labelKey: 'nav.orders', icon: 'M9 4h6v3H9zM9 5H5v16h14V5h-4M9 12h6M9 16h6' },
  { to: '/spending', labelKey: 'nav.finance', icon: 'M3 6h18v12H3zM12 9.5a2.5 2.5 0 100 5 2.5 2.5 0 000-5zM6.5 12h.01M17.5 12h.01' },
  { to: '/demand', labelKey: 'nav.demandForecast', icon: 'M3 17l6-6 4 4 8-8M15 7h6v6' },
  { to: '/restocking', labelKey: 'nav.restocking', icon: 'M20 11a8 8 0 00-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0014.5 4.5L20 16M20 20v-4h-4' },
  { to: '/reports', labelKey: 'nav.reports', icon: 'M6 3h8l5 5v13H6zM14 3v5h5M9 17v-3M12.5 17v-6M16 17v-2' }
]

const emit = defineEmits(['show-profile-details', 'show-tasks'])

const route = useRoute()
const { t } = useI18n()
const { theme, toggleTheme } = useTheme()

const mobileQuery = window.matchMedia('(max-width: 767px)')
const compactQuery = window.matchMedia('(max-width: 1023px)')
const isMobile = ref(mobileQuery.matches)
const isCompact = ref(compactQuery.matches)

const prefersCollapsed = ref(localStorage.getItem(STORAGE_KEY) === 'true')
// Expanding on a compact screen is temporary, so it never overwrites the desktop preference
const isExpandedWhileCompact = ref(false)
const isDrawerOpen = ref(false)
const menuButton = ref(null)
const navigation = ref(null)

const isCollapsed = computed(() => {
  if (isMobile.value) return false
  if (isCompact.value) return !isExpandedWhileCompact.value
  return prefersCollapsed.value
})

const headerButtonLabel = computed(() => {
  if (isMobile.value) return t('sidebar.closeMenu')
  return t(isCollapsed.value ? 'sidebar.expand' : 'sidebar.collapse')
})

const themeLabel = computed(() =>
  t(theme.value === 'dark' ? 'theme.switchToLight' : 'theme.switchToDark')
)

const toggleCollapsed = () => {
  if (isCompact.value) {
    isExpandedWhileCompact.value = !isExpandedWhileCompact.value
    return
  }
  prefersCollapsed.value = !prefersCollapsed.value
  localStorage.setItem(STORAGE_KEY, String(prefersCollapsed.value))
}

const openDrawer = async () => {
  isDrawerOpen.value = true
  await nextTick()
  navigation.value?.querySelector('a')?.focus()
}

const closeDrawer = () => {
  isDrawerOpen.value = false
  menuButton.value?.focus()
}

const openFromMenu = (eventName) => {
  isDrawerOpen.value = false
  emit(eventName)
}

const handleKeydown = (event) => {
  if (event.key === 'Escape' && isDrawerOpen.value) closeDrawer()
}

const syncBreakpoints = () => {
  isMobile.value = mobileQuery.matches
  isCompact.value = compactQuery.matches
  isExpandedWhileCompact.value = false
  isDrawerOpen.value = false
}

watch(() => route.path, () => {
  isDrawerOpen.value = false
})

onMounted(() => {
  window.addEventListener('keydown', handleKeydown)
  mobileQuery.addEventListener('change', syncBreakpoints)
  compactQuery.addEventListener('change', syncBreakpoints)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown)
  mobileQuery.removeEventListener('change', syncBreakpoints)
  compactQuery.removeEventListener('change', syncBreakpoints)
})
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  flex-direction: column;
  width: var(--sidebar-width);
  height: 100vh;
  height: 100dvh;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
}

.sidebar.collapsed {
  width: var(--sidebar-width-collapsed);
}

.sidebar-header {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-3);
}

.collapsed .sidebar-header {
  flex-direction: column;
}

.brand {
  display: flex;
  flex: 1;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
}

.collapsed .brand {
  flex: none;
}

.brand-mark {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: var(--radius-sm);
  background: var(--color-accent-soft);
  color: var(--color-accent);
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name {
  color: var(--color-text);
  font-size: 0.875rem;
  font-weight: 700;
  line-height: 1.3;
}

.brand-subtitle {
  color: var(--color-muted);
  font-size: 0.688rem;
  line-height: 1.3;
}

.icon {
  flex-shrink: 0;
  width: 1.25rem;
  height: 1.25rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.header-button,
.menu-button {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-muted);
  cursor: pointer;
}

.header-button:hover,
.menu-button:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.sidebar-nav {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--space-1);
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-2) var(--space-3);
}

.nav-link,
.theme-button {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: var(--space-3);
  min-height: 2.5rem;
  padding: var(--space-2) var(--space-3);
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-secondary);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 500;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
}

.collapsed .nav-link,
.collapsed .theme-button {
  justify-content: center;
  padding-inline: 0;
}

.nav-link:hover,
.theme-button:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.nav-link.is-active {
  background: var(--gradient-primary);
  color: var(--color-on-gradient);
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}

@media (max-width: 767px) {
  /* Keeps the fixed drawer and button from occupying a grid row */
  .sidebar-shell {
    display: contents;
  }

  .menu-button {
    position: fixed;
    top: var(--space-3);
    left: var(--space-3);
    z-index: 95;
    width: 2.5rem;
    height: 2.5rem;
  }

  .backdrop {
    position: fixed;
    inset: 0;
    z-index: 190;
    background: var(--color-overlay);
  }

  .sidebar {
    position: fixed;
    left: 0;
    z-index: 200;
    visibility: hidden;
    transform: translateX(-100%);
    transition: transform 0.2s ease, visibility 0s 0.2s;
  }

  .sidebar.open {
    visibility: visible;
    transform: translateX(0);
    box-shadow: var(--shadow-md);
    transition: transform 0.2s ease;
  }
}
</style>
