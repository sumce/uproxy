import assert from 'node:assert/strict'
import { readFileSync, statSync } from 'node:fs'
import { resolve, relative, sep } from 'node:path'
const root = resolve('dist')
const html = readFileSync(resolve(root, 'index.html'), 'utf8')
const assets = [...html.matchAll(/(?:src|href)="([^"]+)"/g)].map(match => match[1])
assert(assets.some(path => path.endsWith('.js')), 'Expected JS build asset')
for (const path of assets) {
  assert(path.startsWith('./'), 'All output asset references must be local-relative: ' + path)
  const file = resolve(root, path)
  const rel = relative(root, file)
  assert(rel && rel !== '..' && !rel.startsWith('..' + sep), 'Asset escaped dist')
  assert(statSync(file).size > 0, 'Missing/empty asset ' + path)
}
console.log('PASS: static React build assets are local-relative and nonempty')
