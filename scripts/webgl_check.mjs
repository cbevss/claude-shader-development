#!/usr/bin/env node
// Compile GLSL ES 3.00 shaders in a real WebGL 2 context (headless Chrome) and report errors by line.
// Desktop GLSL drivers accept things WebGL rejects, so run this before shipping to the web.
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { loadPlaywright, serve, openPage } from './browser_lib.mjs';

const USAGE = `Usage: node webgl_check.mjs [options] shader.frag [more.frag | more.vert]

Compiles each file as GLSL ES 3.00. Files ending .vert are vertex shaders, all others fragment.
name.vert and name.frag given together are also linked, which finds mismatched varyings.
A file without #version gets "#version 300 es" and highp float/int defaults. Quoted
#include "file.glsl" is expanded relative to the including file, as in glsl_harness.py.

  --project DIR   folder whose node_modules has playwright-core (default: current folder)
  --channel NAME  chrome (default) or msedge
  --json          machine-readable report
  --help

Source written for a three.js ShaderMaterial relies on declarations three.js adds, so it fails here:
use render_three.mjs for that.

Exit codes: 0 all compiled; 1 compile or link error; 2 bad arguments, missing file or no browser.`;

const HEADER = ['#version 300 es', 'precision highp float;', 'precision highp int;'];

// Inline quoted includes, once each, remembering where every line came from.
async function expand(file, seen = new Set(), stack = []) {
  if (stack.includes(file)) throw new Error(`circular include: ${path.basename(file)}`);
  if (seen.has(file)) return [];
  seen.add(file);
  const text = (await readFile(file, 'utf8')).replace(/^\uFEFF/, '').replace(/\r\n/g, '\n');
  const out = [];
  for (const [index, line] of text.split('\n').entries()) {
    const include = /^\s*#include\s+"([^"]+)"\s*(?:\/\/.*)?$/.exec(line);
    if (include) out.push(...await expand(path.resolve(path.dirname(file), include[1]), seen, [...stack, file]));
    else out.push({ text: line, file: path.basename(file), line: index + 1 });
  }
  return out;
}

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      project: { type: 'string', default: '.' },
      channel: { type: 'string', default: 'chrome' },
      json: { type: 'boolean', default: false },
      help: { type: 'boolean', default: false },
    },
  });
  if (values.help) { console.log(USAGE); return 0; }
  if (positionals.length === 0) { console.error(USAGE); return 2; }

  const shaders = [];
  for (const file of positionals) {
    const lines = await expand(path.resolve(file));
    const own = lines.some((l) => /^\s*#version/.test(l.text));
    const header = own ? [] : HEADER.map((text) => ({ text, file: '<header>', line: 0 }));
    const all = [...header, ...lines];
    shaders.push({
      name: path.basename(file),
      pair: path.resolve(file).replace(/\.(vert|frag)$/, ''),
      stage: file.endsWith('.vert') ? 'vertex' : 'fragment',
      source: all.map((l) => l.text).join('\n'),
      lines: all,
    });
  }

  const playwright = loadPlaywright(values.project);
  const server = await serve({}, '<!doctype html><canvas></canvas>');
  const { browser, page } = await openPage(playwright, { channel: values.channel });
  let report;
  try {
    await page.goto(server.url);
    report = await page.evaluate((list) => {
      const gl = document.querySelector('canvas').getContext('webgl2');
      if (!gl) return { error: 'WebGL 2 is not available in this browser' };
      const compiled = [];
      const results = list.map(({ source, stage }) => {
        const shader = gl.createShader(stage === 'vertex' ? gl.VERTEX_SHADER : gl.FRAGMENT_SHADER);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        const ok = gl.getShaderParameter(shader, gl.COMPILE_STATUS);
        compiled.push({ shader, ok });
        return { ok, log: ok ? '' : gl.getShaderInfoLog(shader) };
      });
      const links = [];
      list.forEach((vertex, v) => list.forEach((fragment, f) => {
        if (vertex.stage !== 'vertex' || fragment.stage !== 'fragment' || vertex.pair !== fragment.pair) return;
        if (!compiled[v].ok || !compiled[f].ok) return;
        const program = gl.createProgram();
        gl.attachShader(program, compiled[v].shader);
        gl.attachShader(program, compiled[f].shader);
        gl.linkProgram(program);
        const ok = gl.getProgramParameter(program, gl.LINK_STATUS);
        links.push({ files: [vertex.name, fragment.name], ok, log: ok ? '' : gl.getProgramInfoLog(program).replace(/\0/g, '').trim() });
      }));
      return { version: gl.getParameter(gl.SHADING_LANGUAGE_VERSION), results, links };
    }, shaders);
  } finally {
    await browser.close();
    server.close();
  }
  if (report.error) { console.error(`error: ${report.error}`); return 2; }

  const files = shaders.map((shader, index) => {
    const { ok, log } = report.results[index];
    const diagnostics = [];
    for (const entry of log.replace(/\0/g, '').split('\n')) {
      const match = /^(?:ERROR|WARNING):\s*\d+:(\d+):\s*(.*)$/.exec(entry.trim());
      if (!match) continue;
      const origin = shader.lines[Number(match[1]) - 1] ?? { file: '<unknown>', line: Number(match[1]), text: '' };
      diagnostics.push({ file: origin.file, line: origin.line, message: match[2], source: origin.text.trim() });
    }
    return { file: shader.name, stage: shader.stage, ok, diagnostics, log };
  });
  const links = report.links;
  const failed = files.some((f) => !f.ok) || links.some((l) => !l.ok);
  if (values.json) {
    console.log(JSON.stringify({ version: report.version, ok: !failed, files, links }, null, 2));
  } else {
    for (const f of files) {
      if (f.ok) console.log(`ok     ${f.file}`);
      else {
        console.error(`FAILED ${f.file}`);
        for (const d of f.diagnostics) console.error(`  ${d.file}:${d.line}: ${d.message}\n      > ${d.source}`);
        if (f.diagnostics.length === 0) console.error(`  ${f.log}`);
      }
    }
    for (const l of links) {
      if (l.ok) console.log(`linked ${l.files.join(' + ')}`);
      else console.error(`LINK FAILED ${l.files.join(' + ')}\n  ${l.log}`);
    }
  }
  return failed ? 1 : 0;
}

main().then((code) => process.exit(code), (error) => { console.error(`error: ${error.message}`); process.exit(2); });
