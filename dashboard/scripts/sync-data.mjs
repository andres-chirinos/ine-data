#!/usr/bin/env node
/**
 * Read-only data sync for the INE Bolivia editorial explorer.
 * Invokes scripts/export_explorer_data.py via uv (or python3 fallback)
 * without mutating data/ or knowledge/.
 */
import { spawnSync } from 'node:child_process';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, '..', '..');
const scriptPath = resolve(repoRoot, 'scripts', 'export_explorer_data.py');

const candidates = [
  ['uv', ['run', '--no-dev', 'python', scriptPath]],
  ['python3', [scriptPath]],
];

let ran = false;
for (const [cmd, args] of candidates) {
  const res = spawnSync(cmd, args, {
    cwd: repoRoot,
    stdio: 'inherit',
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' },
  });
  if (res.error) continue;
  if (res.status === 0) {
    ran = true;
    break;
  }
  process.exit(res.status ?? 1);
}

if (!ran) {
  console.error('Could not execute scripts/export_explorer_data.py via uv or python3.');
  process.exit(1);
}
