import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { chromium } from 'playwright'

const url = 'http://127.0.0.1:4179'
const server = spawn(process.execPath, [
  'node_modules/vite/bin/vite.js', 'preview', '--host', '127.0.0.1', '--port', '4179', '--strictPort',
], { stdio: ['ignore', 'pipe', 'inherit'] })
let browser

try {
  const deadline = Date.now() + 10_000
  while (Date.now() < deadline) {
    if (server.exitCode !== null) throw new Error('Vite preview could not start')
    try {
      if ((await fetch(url)).ok) break
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  browser = await chromium.launch({ channel: process.env.CHAT_TEST_BROWSER || 'msedge' })
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } })
  const requests = []
  let release
  const held = new Promise((resolve) => { release = resolve })
  const headers = {
    'access-control-allow-origin': '*',
    'access-control-allow-methods': 'GET, POST, OPTIONS',
    'access-control-allow-headers': 'content-type',
  }
  await page.route('**/api/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    const fulfill = (json, status = 200) => route.fulfill({ headers, json, status })
    if (route.request().method() === 'OPTIONS') return route.fulfill({ status: 204, headers })
    if (path === '/api/languages') return fulfill([{ code: 'en', name: 'English' }, { code: 'te', name: 'Telugu' }])
    if (path === '/api/scheme-filters') return fulfill({ states: ['Telangana'], categories: ['Education'] })
    if (path !== '/api/chat') return fulfill({}, 404)
    requests.push(route.request().postDataJSON())
    if (requests.length === 1) {
      await held
      return fulfill({ error: { code: 'generation_unavailable', message: 'Please retry.' } }, 503)
    }
    if (requests.at(-1).message === 'No matching schemes') {
      return fulfill({ answer: '', language: 'te', status: 'no_results', sources: [] })
    }
    return fulfill({
      answer: '**పథకం** వివరాలు [1]\n- మొదటి ప్రయోజనం\n<span id="unsafe-html">Plain text only</span>',
      language: 'te', status: 'success',
      sources: [{
        citation_id: 1, scheme_id: 'fixture', scheme_name: 'Example Scheme',
        section: 'eligibility', source_url: 'https://example.org/scheme',
      }],
    })
  })
  await page.goto(url + '/chat?q=Initial%20question')
  const question = page.getByLabel('Your question')
  assert.equal(await question.inputValue(), 'Initial question')
  await page.getByLabel('Language').selectOption('te')
  await page.getByLabel('State').fill('Telangana')
  await page.getByLabel('Category').fill('Education')
  await question.fill('ఈ పథకం గురించి చెప్పండి')
  await page.getByRole('button', { name: 'Send question' }).click()
  await page.getByText('Looking up schemes and preparing an answer…').waitFor()
  release()
  await page.getByRole('alert').waitFor()
  assert.equal(await page.getByRole('alert').textContent(), 'Please retry.')
  await page.getByRole('button', { name: 'Retry' }).click()
  await page.getByText('Example Scheme', { exact: false }).waitFor()
  assert.deepEqual(requests[1], requests[0])
  assert.equal(requests[1].language, 'te')
  assert.deepEqual(requests[1].filters, { state: 'Telangana', category: 'Education' })
  assert.equal(await page.locator('[lang="te"] strong').textContent(), 'పథకం')
  assert.equal(await page.locator('#unsafe-html').count(), 0)
  assert.equal(await page.getByRole('link', { name: 'Scheme details' }).getAttribute('href'), '/schemes/fixture')
  assert.equal(await page.getByRole('link', { name: 'Official source' }).getAttribute('href'), 'https://example.org/scheme')
  await page.getByRole('link', { name: '[1]', exact: true }).click()
  assert.match(page.url(), /#source-1-1$/)
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)

  const latestTurn = () => page.getByRole('article', { name: 'Conversation turn' }).last()
  for (const text of ['Second question', 'Third question', 'Fourth question', 'No matching schemes', 'Follow-up']) {
    await question.fill(text)
    await page.getByRole('button', { name: 'Send question' }).click()
    if (text === 'No matching schemes') {
      await latestTurn().getByText('The scheme search found no sources', { exact: false }).waitFor()
    } else {
      await latestTurn().getByText('Example Scheme', { exact: false }).waitFor()
    }
  }
  const sentHistory = requests.at(-1).history
  assert.deepEqual(sentHistory.map(({ role }) => role), [
    'user', 'assistant', 'user', 'assistant', 'user', 'assistant', 'user',
  ])
  assert.deepEqual(sentHistory.filter(({ role }) => role === 'user').map(({ content }) => content), [
    'Second question', 'Third question', 'Fourth question', 'No matching schemes',
  ])
  await page.getByRole('button', { name: 'New chat' }).click()
  await page.getByText('What would you like to know?').waitFor()
  assert.equal(await page.getByRole('article', { name: 'Conversation turn' }).count(), 0)
  console.log('Chat browser smoke passed: draft, Telugu, filters, loading, retry, citations, safe markup, mobile, paired history and reset.')
} finally {
  try {
    await browser?.close()
  } finally {
    if (server.exitCode === null) {
      server.kill()
      await once(server, 'exit')
    }
  }
}
