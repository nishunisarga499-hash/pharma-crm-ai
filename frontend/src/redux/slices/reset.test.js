import test from 'node:test'
import assert from 'node:assert/strict'

// Minimal localStorage stub so services/api.js imports cleanly under Node
globalThis.localStorage = {
  _store: new Map(),
  getItem(k) { return this._store.get(k) ?? null },
  setItem(k, v) { this._store.set(k, String(v)) },
  removeItem(k) { this._store.delete(k) },
}

const { default: chatReducer, resetChat, setDraftData } = await import('./chatSlice.js')
const { default: interactionReducer, resetInteraction } = await import('./interactionSlice.js')

test('resetChat clears messages, extractedData, draftData, lastAction, and status', () => {
  const populated = {
    messages: [{ role: 'user', content: 'Hi' }, { role: 'ai', content: 'Hello' }],
    extractedData: { hcp_name: 'Dr. Sharma' },
    draftData: { hcp_name: 'Dr. Sharma', date: '2026-12-22' },
    lastAction: 'log_interaction',
    status: 'succeeded',
  }
  const next = chatReducer(populated, resetChat())
  assert.deepEqual(next, {
    messages: [],
    extractedData: null,
    draftData: null,
    lastAction: null,
    status: 'idle',
  })
})

test('setDraftData updates draftData without overwriting extractedData', () => {
  const state = {
    messages: [],
    extractedData: { hcp_name: 'Dr. Sharma', products: [] },
    draftData: { hcp_name: 'Dr. Sharma', products: [] },
    lastAction: 'log_interaction',
    status: 'succeeded',
  }
  const edited = { hcp_name: 'Dr. Sharma', products: ['CardioPlus'] }
  const next = chatReducer(state, setDraftData(edited))
  assert.deepEqual(next.draftData, edited)
  assert.deepEqual(next.extractedData, state.extractedData)
})

test('resetInteraction clears activeInteraction, searchResults, status, and error', () => {
  const populated = {
    activeInteraction: { id: 5, hcp_name: 'Dr. Sharma' },
    searchResults: [{ id: 5, hcp_name: 'Dr. Sharma' }],
    status: 'failed',
    error: 'Network error',
  }
  const next = interactionReducer(populated, resetInteraction())
  assert.deepEqual(next, {
    activeInteraction: null,
    searchResults: [],
    status: 'idle',
    error: null,
  })
})
