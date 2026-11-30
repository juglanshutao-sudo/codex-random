import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { createGzip } from 'node:zlib';
import { pipeline } from 'node:stream/promises';
import { createWriteStream } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const root = resolve(fileURLToPath(new URL('..', import.meta.url)));
export class Simulator {
  constructor(archive) {
    this.id = 0;
    this.pending = new Map();
    this.stderr = '';
    this.archive = archive ? createGzip({level: 2}) : null;
    if (this.archive) {
      this.saved = pipeline(this.archive, createWriteStream(archive));
      this.saved.catch(() => {});
    }
    this.child = spawn(process.execPath, [join(root, 'node_modules/beyond-simulator-mcp/dist/index.js'), '--workspace', root], {
      cwd: root, windowsHide: true, stdio: ['pipe', 'pipe', 'pipe'],
      env: {...process.env, NODE_USE_ENV_PROXY: '1', QXQY_IMAGE_CACHE_DIR: join(root, 'work/image-cache')}
    });
    this.child.stderr.setEncoding('utf8').on('data', chunk => { this.stderr = (this.stderr + chunk).slice(-16000); });
    const fail = err => { for (const p of this.pending.values()) p.reject(err); this.pending.clear(); };
    this.child.once('error', fail);
    this.child.once('exit', (status, signal) => fail(new Error(`Simulator exited (${status ?? signal}): ${this.stderr}`)));
    createInterface({input: this.child.stdout}).on('line', line => {
      try {
        const answer = JSON.parse(line);
        this.pending.get(answer.id)?.resolve(answer);
        this.pending.delete(answer.id);
      } catch (err) { fail(err); }
    });
  }
  write(msg) { this.child.stdin.write(`${JSON.stringify(msg)}\n`); }
  async request(method, params = {}) {
    const msg = {jsonrpc: '2.0', id: ++this.id, method, params};
    let timer;
    const answer = await new Promise((resolve, reject) => {
      timer = setTimeout(() => {this.pending.delete(msg.id); reject(new Error(`Timeout: ${method}/${params.name || ''}`));}, 120000);
      this.pending.set(msg.id, {resolve, reject}); this.write(msg);
    }).finally(() => clearTimeout(timer));
    if (this.archive) await new Promise((resolve, reject) => {
      this.archive.write(JSON.stringify({request: msg, response: answer}) + '\n', err => err ? reject(err) : resolve());
    });
    if (answer.error) throw new Error(JSON.stringify(answer.error));
    return answer.result;
  }
  async initialize() {
    const info = await this.request('initialize', {protocolVersion: '2024-11-05', capabilities: {}, clientInfo: {name:'paimon-level-verification',version:'1'}});
    this.write({jsonrpc:'2.0',method:'notifications/initialized'});
    return info;
  }
  async raw(name, args = {}) {
    const result = await this.request('tools/call', {name, arguments: args});
    if (result.isError) throw new Error(`${name}: ${result.content?.[0]?.text}`);
    return result;
  }
  async call(name, args) { return (await this.raw(name, args)).structuredContent; }
  async close() {
    this.child.stdin.end(); this.child.kill();
    if (this.archive) { this.archive.end(); await this.saved; }
  }
}
