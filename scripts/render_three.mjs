#!/usr/bin/env node
// Run a three.js scene module in headless Chrome, save the frames it returns, and fail on
// any shader error the renderer logs.
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { loadPlaywright, serve, openPage } from './browser_lib.mjs';

const USAGE = `Usage: node render_three.mjs --scene scene.mjs --out DIR [options]

The scene module's default export is  async ({ width, height, params }) => ({ frames, report })
where frames is [{ name, dataURL }] (PNG) and report is any JSON value. It may import "three",
"three/webgpu", "three/tsl" and "three/addons/...".

  --scene FILE     scene module (plain .mjs or .js; no bundler, so no ?raw, .ts or .glsl imports)
  --root DIR       folder served to the page; imports outside it fail (default: parent of the scene's folder)
  --out DIR        where the PNG frames and report.json are written
  --project DIR    folder whose node_modules has three and playwright-core (default: .)
  --size WxH       default 640x640
  --param k=v      passed to the scene (repeatable)
  --channel NAME   chrome (default) or msedge
  --timeout SEC    give up on a scene that never finishes (default 120)
  --browser-arg A  extra browser flag, for example --browser-arg=--enable-unsafe-webgpu
  --help

Exit codes: 0 rendered cleanly; 1 shader or script error; 2 bad arguments or setup.`;

async function main() {
  const { values } = parseArgs({
    options: {
      scene: { type: 'string' },
      out: { type: 'string' },
      root: { type: 'string' },
      timeout: { type: 'string', default: '120' },
      project: { type: 'string', default: '.' },
      size: { type: 'string', default: '640x640' },
      param: { type: 'string', multiple: true, default: [] },
      channel: { type: 'string', default: 'chrome' },
      'browser-arg': { type: 'string', multiple: true, default: [] },
      help: { type: 'boolean', default: false },
    },
  });
  if (values.help) { console.log(USAGE); return 0; }
  const size = /^(\d+)x(\d+)$/.exec(values.size);
  const seconds = Number(values.timeout);
  if (!values.scene || !values.out || !size || !(seconds > 0)) { console.error(USAGE); return 2; }

  const scene = path.resolve(values.scene);
  const root = values.root ? path.resolve(values.root) : path.dirname(path.dirname(scene));
  const relative = path.relative(root, scene).split(path.sep).map(encodeURIComponent).join('/');
  if (relative.startsWith('..') || path.isAbsolute(path.relative(root, scene))) {
    console.error('error: --scene must be inside --root');
    return 2;
  }
  const params = Object.fromEntries(values.param.map((p) => {
    const at = p.indexOf('=');
    return [p.slice(0, at), p.slice(at + 1)];
  }));
  const importMap = {
    imports: {
      three: '/modules/three/build/three.module.js',
      'three/webgpu': '/modules/three/build/three.webgpu.js',
      'three/tsl': '/modules/three/build/three.tsl.js',
      'three/addons/': '/modules/three/examples/jsm/',
    },
  };
  const index = `<!doctype html><meta charset="utf-8"><script type="importmap">${JSON.stringify(importMap)}</script>`;

  const playwright = loadPlaywright(values.project);
  const server = await serve({ '/modules/': path.resolve(values.project, 'node_modules'), '/src/': root }, index);
  const { browser, page, messages } = await openPage(playwright, { channel: values.channel, args: values['browser-arg'] });
  let result;
  let failure = null;
  try {
    await page.goto(server.url);
    const run = page.evaluate(async ([url, options]) => {
      const module = await import(url);
      return module.default(options);
    }, [`/src/${relative}`, { width: Number(size[1]), height: Number(size[2]), params }]);
    let timer;
    const late = new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error(`scene did not finish within ${seconds} s`)), seconds * 1000);
    });
    run.catch(() => {});           // closing the browser after a timeout rejects this one too
    result = await Promise.race([run, late]).finally(() => clearTimeout(timer));
  } catch (error) {
    failure = String(error.message ?? error);
  } finally {
    await browser.close();
    server.close();
  }

  const errors = messages.filter((m) => m.type === 'error' || m.type === 'pageerror').map((m) => m.text);
  const warnings = messages.filter((m) => m.type === 'warning').map((m) => m.text);
  if (failure) errors.push(failure);
  const out = path.resolve(values.out);
  await mkdir(out, { recursive: true });
  for (const frame of result?.frames ?? []) {
    const name = path.basename(frame.name);
    await writeFile(path.join(out, `${name}.png`), Buffer.from(frame.dataURL.split(',')[1], 'base64'));
    console.log(`wrote ${name}.png`);
  }
  const report = { scene: path.basename(scene), report: result?.report ?? null, errors, warnings };
  await writeFile(path.join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report.report, null, 2));
  for (const warning of warnings) console.error(`warning: ${warning}`);
  for (const error of errors) console.error(`error: ${error}`);
  return errors.length ? 1 : 0;
}

main().then((code) => process.exit(code), (error) => { console.error(`error: ${error.message}`); process.exit(2); });
