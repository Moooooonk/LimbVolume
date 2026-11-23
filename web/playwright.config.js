import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from '@playwright/test';

const port = Number(process.env.LIMBVOLUME_E2E_PORT ?? 8765);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error('LIMBVOLUME_E2E_PORT must be a valid TCP port.');
}
const origin = `http://127.0.0.1:${port}`;
const temporary = mkdtempSync(join(tmpdir(), 'limbvolume-browser-'));
process.once('exit', () => rmSync(temporary, { recursive: true, force: true }));

export default defineConfig({
  testDir: './e2e',
  outputDir: join(temporary, 'test-results'),
  reporter: 'list',
  workers: 1,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: origin,
    browserName: 'chromium',
    launchOptions: {
      args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
    }
  },
  webServer: {
    command: `python -m uvicorn api.app:app --host 127.0.0.1 --port ${port}`,
    cwd: fileURLToPath(new URL('..', import.meta.url)),
    env: { LIMBVOLUME_STORAGE: join(temporary, 'records') },
    url: `${origin}/api/health`
  }
});
