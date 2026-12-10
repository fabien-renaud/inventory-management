<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="loadFailed" class="error">{{ t('restocking.loadError') }}</div>
    <div v-else>
      <div class="card">
        <div class="budget-header">
          <label for="restocking-budget" class="card-title">{{ t('restocking.budget') }}</label>
          <output for="restocking-budget" class="budget-value">{{ formatMoney(budget) }}</output>
        </div>
        <input
          id="restocking-budget"
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          :max="maximumBudget"
          :step="budgetStep"
          :disabled="submitting"
        />
        <div class="budget-range">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ formatMoney(maximumBudget) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.orderTotal') }}</div>
          <div class="stat-value">{{ formatMoney(orderTotal) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ formatMoney(remainingBudget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.orderLeadTime') }}</div>
          <div class="stat-value">
            {{ recommendedLines.length ? t('restocking.days', { count: orderLeadTime }) : '-' }}
          </div>
        </div>
      </div>

      <div v-if="confirmedOrderNumber" class="confirmation" role="status">
        {{ t('restocking.orderPlaced', { orderNumber: confirmedOrderNumber }) }}
        <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>

      <div class="card">
        <div class="card-header recommendation-header">
          <h3 class="card-title">{{ t('restocking.recommendation') }} ({{ recommendedLines.length }})</h3>
          <button
            type="button"
            class="place-order-button"
            :disabled="submitting || recommendedLines.length === 0"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendedLines.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table class="restocking-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.demandGap') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in recommendedLines" :key="line.item_sku">
                <td>{{ translateProductName(line.item_name) }}</td>
                <td><strong>{{ line.item_sku }}</strong></td>
                <td>
                  <span :class="['badge', line.trend]">{{ t(`trends.${line.trend}`) }}</span>
                </td>
                <td>{{ line.gap }}</td>
                <td>
                  <strong>{{ line.quantity }}</strong>
                  <span v-if="line.quantity < line.gap" class="badge warning partial-badge">
                    {{ t('restocking.partial') }}
                  </span>
                </td>
                <td>{{ formatMoney(line.unit_cost) }}</td>
                <td><strong>{{ formatMoney(line.lineTotal) }}</strong></td>
                <td>{{ t('restocking.days', { count: line.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const BUDGET_STEP = 100

// Money arithmetic is done in integer cents to avoid floating point drift
const toCents = (amount) => Math.round(amount * 100)
const demandGap = (forecast) => forecast.forecasted_demand - forecast.current_demand
const roundUpToStep = (amount) => Math.ceil(amount / BUDGET_STEP) * BUDGET_STEP

// Greedy fill, largest demand gap first; the last affordable quantity may only partly cover a gap
const recommendLines = (forecasts, budget) => {
  const candidates = forecasts
    .map(forecast => ({ ...forecast, gap: demandGap(forecast) }))
    .filter(candidate => candidate.gap > 0)
    .sort((a, b) => b.gap - a.gap || a.item_sku.localeCompare(b.item_sku))

  let remainingCents = toCents(budget)
  const lines = []
  for (const candidate of candidates) {
    const unitCents = toCents(candidate.unit_cost)
    const quantity = Math.min(candidate.gap, Math.floor(remainingCents / unitCents))
    if (quantity <= 0) continue

    remainingCents -= quantity * unitCents
    lines.push({ ...candidate, quantity, lineTotal: (quantity * unitCents) / 100 })
  }
  return lines
}

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const loadFailed = ref(false)
    const forecasts = ref([])
    const budget = ref(0)
    const submitting = ref(false)
    const submitError = ref(null)
    const confirmedOrderNumber = ref(null)

    const maximumBudget = computed(() => {
      const totalCents = forecasts.value.reduce(
        (sum, forecast) => sum + Math.max(demandGap(forecast), 0) * toCents(forecast.unit_cost),
        0
      )
      return roundUpToStep(totalCents / 100)
    })

    const recommendedLines = computed(() => recommendLines(forecasts.value, budget.value))

    const orderTotal = computed(() => {
      return recommendedLines.value.reduce((sum, line) => sum + toCents(line.lineTotal), 0) / 100
    })

    const remainingBudget = computed(() => (toCents(budget.value) - toCents(orderTotal.value)) / 100)

    const orderLeadTime = computed(() => {
      return Math.max(0, ...recommendedLines.value.map(line => line.lead_time_days))
    })

    const formatMoney = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

    const loadForecasts = async () => {
      try {
        forecasts.value = await api.getDemandForecasts()
        budget.value = roundUpToStep(maximumBudget.value / 2)
      } catch (err) {
        loadFailed.value = true
        console.error('Failed to load demand forecasts:', err)
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (submitting.value || recommendedLines.value.length === 0) return

      submitting.value = true
      submitError.value = null
      confirmedOrderNumber.value = null
      try {
        const order = await api.createRestockingOrder({
          budget: budget.value,
          items: recommendedLines.value.map(({ item_sku, quantity }) => ({ item_sku, quantity }))
        })
        confirmedOrderNumber.value = order.order_number
      } catch (err) {
        // Validation errors return a list in `detail`; only a plain message is readable
        const detail = err.response?.data?.detail
        submitError.value = typeof detail === 'string' ? detail : t('restocking.submitError')
      } finally {
        submitting.value = false
      }
    }

    watch(budget, () => {
      confirmedOrderNumber.value = null
      submitError.value = null
    })

    onMounted(loadForecasts)

    return {
      t,
      translateProductName,
      loading,
      loadFailed,
      budget,
      budgetStep: BUDGET_STEP,
      maximumBudget,
      recommendedLines,
      orderTotal,
      remainingBudget,
      orderLeadTime,
      submitting,
      submitError,
      confirmedOrderNumber,
      formatMoney,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-text);
}

.budget-slider {
  width: 100%;
  accent-color: var(--color-accent);
  cursor: pointer;
}

.budget-range {
  display: flex;
  justify-content: space-between;
  color: var(--color-muted);
  font-size: 0.813rem;
}

.recommendation-header {
  flex-wrap: wrap;
  gap: var(--space-3);
}

.place-order-button {
  padding: var(--space-2) var(--space-5);
  background: var(--gradient-primary);
  color: var(--color-on-gradient);
  border: none;
  border-radius: var(--radius-sm);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-button:hover:not(:disabled) {
  filter: brightness(1.1);
}

.place-order-button:disabled {
  background: var(--color-surface-muted);
  color: var(--color-muted);
  cursor: not-allowed;
}

.confirmation {
  background: var(--color-success-soft);
  border: 1px solid var(--color-success);
  color: var(--color-success);
  padding: var(--space-4);
  border-radius: var(--radius-sm);
  margin-bottom: var(--space-4);
  font-size: 0.938rem;
}

.confirmation a {
  color: inherit;
  font-weight: 600;
  margin-left: var(--space-2);
}

.restocking-table {
  min-width: 48rem;
}

.partial-badge {
  margin-left: var(--space-2);
}

.empty-state {
  padding: var(--space-6) var(--space-4);
  text-align: center;
  color: var(--color-muted);
  font-size: 0.875rem;
}
</style>
