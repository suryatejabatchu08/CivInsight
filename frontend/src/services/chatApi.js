import { apiRequest } from './api.js'

export const sendChatMessage = (request, signal) =>
  apiRequest('/chat', { method: 'POST', body: request, signal })

export const listLanguages = (signal) => apiRequest('/languages', { signal })
