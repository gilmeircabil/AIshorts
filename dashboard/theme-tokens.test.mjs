import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')

const THEME_FILES = [
  'design.md',
  'dashboard/src/tokens.css',
  'dashboard/tailwind.config.js',
  'dashboard/index.html',
  'dashboard/seo/render.js',
  'dashboard/seo/nav.js',
  'dashboard/seo/components.js',
  'dashboard/seo/landing-fallback.js',
  'mcp_ui.py',
]

const LEGACY_TOKENS = [
  'oklch(13% 0.014 265',
  'oklch(16.5% 0.015 265',
  'oklch(20% 0.016 265',
  'oklch(96% 0.006 262',
  'oklch(86% 0.01 262',
  'oklch(64% 0.012 262',
  'oklch(76% 0.17 50',
  'oklch(17% 0.03 50',
  'oklch(68% 0.16 18',
  '#0b0d12',
]

const EXPECTED_TOKENS = [
  'oklch(21% 0.005 85',
  'oklch(25% 0.005 85',
  'oklch(29.5% 0.006 85',
  'oklch(92% 0.012 85',
  'oklch(81% 0.009 85',
  'oklch(64% 0.007 85',
  'oklch(90% 0.014 85',
  'oklch(20% 0.005 85',
]

test('no legacy near-black Night Foundry tokens remain', () => {
  for (const rel of THEME_FILES) {
    const text = readFileSync(resolve(ROOT, rel), 'utf8')
    for (const legacy of LEGACY_TOKENS) {
      assert.equal(text.includes(legacy), false, `Legacy token ${legacy} found in ${rel}`)
    }
  }
})

test('core files define soft-charcoal and dirty-white palette', () => {
  for (const rel of ['design.md', 'dashboard/src/tokens.css', 'dashboard/tailwind.config.js']) {
    const text = readFileSync(resolve(ROOT, rel), 'utf8')
    for (const token of EXPECTED_TOKENS) {
      assert.equal(text.includes(token), true, `Missing ${token} in ${rel}`)
    }
  }
  const html = readFileSync(resolve(ROOT, 'dashboard/index.html'), 'utf8')
  assert.equal(html.includes('content="#1c1b19"'), true, 'index.html theme-color should be #1c1b19')
})
