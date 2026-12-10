<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" role="dialog" aria-modal="true" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ t(mode === 'create' ? 'purchaseOrder.createTitle' : 'purchaseOrder.viewTitle') }}
            </h3>
            <button type="button" class="close-button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-header">
              <h4 class="item-name">{{ translateProductName(backlogItem.item_name) }}</h4>
              <div class="item-sku">{{ t('purchaseOrder.sku') }}: {{ backlogItem.item_sku }}</div>
            </div>

            <form v-if="mode === 'create'" id="purchase-order-form" class="form-grid" @submit.prevent="submit">
              <label class="field full-width">
                <span class="field-label">{{ t('purchaseOrder.supplierName') }}</span>
                <input v-model="form.supplierName" type="text" required />
              </label>
              <label class="field">
                <span class="field-label">{{ t('purchaseOrder.quantity') }}</span>
                <input v-model.number="form.quantity" type="number" min="1" step="1" required />
              </label>
              <label class="field">
                <span class="field-label">{{ t('purchaseOrder.unitCostUsd') }}</span>
                <input v-model.number="form.unitCost" type="number" min="0.01" step="0.01" required />
              </label>
              <label class="field">
                <span class="field-label">{{ t('purchaseOrder.expectedDeliveryDate') }}</span>
                <input v-model="form.expectedDeliveryDate" type="date" required />
              </label>
              <div class="field">
                <span class="field-label">{{ t('purchaseOrder.totalCost') }}</span>
                <span class="field-value">{{ formattedFormTotal }}</span>
              </div>
              <label class="field full-width">
                <span class="field-label">{{ t('purchaseOrder.notes') }}</span>
                <textarea v-model="form.notes" rows="3"></textarea>
              </label>
              <div v-if="errorKey" class="error-message full-width" role="alert">{{ t(errorKey) }}</div>
            </form>

            <div v-else-if="loading" class="state-message">{{ t('common.loading') }}</div>
            <div v-else-if="errorKey" class="error-message" role="alert">{{ t(errorKey) }}</div>
            <dl v-else-if="purchaseOrder" class="form-grid">
              <div v-for="detail in details" :key="detail.label" class="field">
                <dt class="field-label">{{ t(detail.label) }}</dt>
                <dd class="field-value">{{ detail.value }}</dd>
              </div>
            </dl>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">
              {{ t(mode === 'create' ? 'common.cancel' : 'common.close') }}
            </button>
            <button
              v-if="mode === 'create'"
              type="submit"
              form="purchase-order-form"
              class="btn-primary"
              :disabled="!isValid || submitting"
            >
              {{ t(submitting ? 'purchaseOrder.submitting' : 'purchaseOrder.submit') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  backlogItem: {
    type: Object,
    default: null
  },
  mode: {
    type: String,
    default: 'create',
    validator: (value) => ['create', 'view'].includes(value)
  }
})

const emit = defineEmits(['close', 'po-created'])

const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

const form = ref({})
const purchaseOrder = ref(null)
const loading = ref(false)
const submitting = ref(false)
const errorKey = ref(null)
// Bumped on every reset so responses from a previous opening are ignored
let session = 0

const emptyForm = () => {
  const shortage = props.backlogItem
    ? props.backlogItem.quantity_needed - props.backlogItem.quantity_available
    : 0
  return {
    supplierName: '',
    quantity: shortage > 0 ? shortage : '',
    unitCost: '',
    expectedDeliveryDate: '',
    notes: ''
  }
}

const isValid = computed(() => {
  const { supplierName = '', quantity, unitCost, expectedDeliveryDate } = form.value
  return supplierName.trim() !== '' &&
    Number.isInteger(quantity) && quantity > 0 &&
    typeof unitCost === 'number' && unitCost > 0 &&
    /^\d{4}-\d{2}-\d{2}$/.test(expectedDeliveryDate)
})

const formatMoney = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

const formattedFormTotal = computed(() => {
  const total = Number(form.value.quantity) * Number(form.value.unitCost)
  return formatMoney(total > 0 ? total : 0)
})

const formatDate = (dateString) => {
  // A date without a time would be parsed as UTC and could display as the previous day
  const date = new Date(dateString.includes('T') ? dateString : `${dateString}T00:00:00`)
  if (isNaN(date.getTime())) return dateString
  const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
  return date.toLocaleDateString(locale, { year: 'numeric', month: 'long', day: 'numeric' })
}

const details = computed(() => {
  const order = purchaseOrder.value
  if (!order) return []
  const rows = [
    ['id', order.id],
    ['status', order.status === 'Submitted' ? t('purchaseOrder.submitted') : order.status],
    ['supplierName', order.supplier_name],
    ['quantity', order.quantity],
    ['unitCost', formatMoney(order.unit_cost)],
    ['totalCost', formatMoney(order.quantity * order.unit_cost)],
    ['createdDate', formatDate(order.created_date)],
    ['expectedDeliveryDate', formatDate(order.expected_delivery_date)]
  ]
  if (order.notes) rows.push(['notes', order.notes])
  return rows.map(([key, value]) => ({ label: `purchaseOrder.${key}`, value }))
})

const loadPurchaseOrder = async () => {
  const requestSession = session
  loading.value = true
  try {
    const response = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
    if (requestSession === session) purchaseOrder.value = response
  } catch (err) {
    console.error('Failed to load purchase order:', err)
    if (requestSession !== session) return
    errorKey.value = err.response?.status === 404 ? 'purchaseOrder.notFound' : 'purchaseOrder.loadError'
  } finally {
    if (requestSession === session) loading.value = false
  }
}

const submit = async () => {
  if (!isValid.value || submitting.value) return
  const requestSession = session
  submitting.value = true
  errorKey.value = null
  try {
    const created = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.value.supplierName.trim(),
      quantity: form.value.quantity,
      unit_cost: form.value.unitCost,
      expected_delivery_date: form.value.expectedDeliveryDate,
      notes: form.value.notes.trim() || null
    })
    // Emitted even if the modal was closed meanwhile: the order exists
    emit('po-created', created)
  } catch (err) {
    console.error('Failed to create purchase order:', err)
    if (requestSession !== session) return
    errorKey.value = err.response?.status === 409 ? 'purchaseOrder.alreadyExists' : 'purchaseOrder.createError'
  } finally {
    if (requestSession === session) submitting.value = false
  }
}

watch(
  () => [props.isOpen, props.backlogItem?.id, props.mode],
  () => {
    // Keep the content in place while the closing transition runs
    if (!props.isOpen || !props.backlogItem) return
    session += 1
    form.value = emptyForm()
    purchaseOrder.value = null
    loading.value = false
    submitting.value = false
    errorKey.value = null
    if (props.mode === 'view') loadPurchaseOrder()
  },
  { immediate: true }
)

const close = () => {
  emit('close')
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-4);
  background: var(--color-overlay);
  font-family: var(--font-sans);
}

.modal-container {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 600px;
  max-height: calc(100vh - 2 * var(--space-4));
  max-height: calc(100dvh - 2 * var(--space-4));
  overflow: hidden;
  background: var(--color-surface);
  color: var(--color-text);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-4) var(--space-5);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: -0.015em;
}

.close-button {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  padding: var(--space-2);
  background: none;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--color-muted);
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}

.close-button:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-5);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
  padding: var(--space-4) var(--space-5);
  border-top: 1px solid var(--color-border);
}

.btn-secondary {
  padding: var(--space-2) var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  color: var(--color-text-secondary);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s ease;
}

.btn-secondary:hover {
  background: var(--color-surface-muted);
}

.btn-primary {
  padding: var(--space-2) var(--space-4);
  background: var(--gradient-primary);
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  color: var(--color-on-gradient);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.close-button:focus-visible,
.btn-secondary:focus-visible,
.btn-primary:focus-visible,
input:focus-visible,
textarea:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

.item-header {
  padding-bottom: var(--space-4);
  margin-bottom: var(--space-5);
  border-bottom: 1px solid var(--color-border);
}

.item-name {
  margin: 0 0 var(--space-1);
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--color-text);
  overflow-wrap: anywhere;
}

.item-sku {
  font-family: ui-monospace, monospace;
  font-size: 0.875rem;
  color: var(--color-muted);
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr));
  gap: var(--space-4);
  margin: 0;
}

.field {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  min-width: 0;
}

.full-width {
  grid-column: 1 / -1;
}

.field-label {
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--color-muted);
}

.field-value {
  margin: 0;
  font-size: 0.9375rem;
  font-weight: 500;
  color: var(--color-text);
  overflow-wrap: anywhere;
}

input,
textarea {
  width: 100%;
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  color: var(--color-text);
  font-family: inherit;
  font-size: 0.875rem;
}

textarea {
  resize: vertical;
}

.state-message {
  color: var(--color-muted);
}

.error-message {
  padding: var(--space-3) var(--space-4);
  background: var(--color-danger-soft);
  border-radius: var(--radius-sm);
  color: var(--color-danger);
  font-size: 0.875rem;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
