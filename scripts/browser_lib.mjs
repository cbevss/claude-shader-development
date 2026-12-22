// Shared by webgl_check.mjs and render_three.mjs: find playwright-core in the user's project,
// serve files over localhost and open a headless browser. Nothing here opens a window.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';

const TYPES = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.html': 'text/html' };

export function loadPlaywright(projectDir) {
  const require = createRequire(path.resolve(projectDir, 'package.json'));
  try {
    return require('playwright-core');
  } catch {
    throw new Error(`playwright-core is not installed under ${path.basename(path.resolve(projectDir))}; run "npm install" there or pass --project`);
  }
}

// mounts: { '/prefix/': directory }. index: HTML served at "/".
export async function serve(mounts, index) {
  const server = createServer(async (request, response) => {
    const url = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    if (url === '/') {
      response.writeHead(200, { 'content-type': 'text/html' });
      response.end(index);
      return;
    }
    if (url === '/favicon.ico') {
      response.writeHead(204);
      response.end();
      return;
    }
    for (const [prefix, directory] of Object.entries(mounts)) {
      if (!url.startsWith(prefix)) continue;
      const root = path.resolve(directory);
      const file = path.resolve(root, url.slice(prefix.length));
      if (file !== root && !file.startsWith(root + path.sep)) break;
      try {
        const body = await readFile(file);
        response.writeHead(200, { 'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream' });
        response.end(body);
        return;
      } catch {
        break;
      }
    }
    response.writeHead(404);
    response.end('not found');
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  return { url: `http://127.0.0.1:${server.address().port}/`, close: () => server.close() };
}

export async function openPage(playwright, { channel = 'chrome', args = [] } = {}) {
  const browser = await playwright.chromium.launch({ channel, headless: true, args });
  const page = await browser.newPage();
  const messages = [];
  page.on('console', (message) => messages.push({ type: message.type(), text: message.text() }));
  page.on('pageerror', (error) => messages.push({ type: 'pageerror', text: String(error.stack ?? error) }));
  return { browser, page, messages };
}
