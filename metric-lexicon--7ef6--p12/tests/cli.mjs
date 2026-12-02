import { spawn } from 'node:child_process';
import { closeSync, mkdtempSync, openSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const cli = fileURLToPath(new URL('../lexicon.mjs', import.meta.url));

export async function invoke(args, input = '') {
  const dir = mkdtempSync(join(tmpdir(), 'lexicon-cli-'));
  const [stdin, stdout, stderr] = ['stdin', 'stdout', 'stderr'].map(name => join(dir, name));
  try {
    writeFileSync(stdin, input);
    const stdio = [openSync(stdin, 'r'), openSync(stdout, 'w'), openSync(stderr, 'w')];
    const status = await new Promise((resolve, reject) => {
      try {
        const child = spawn(process.execPath, [cli, ...args], { stdio });
        child.on('error', reject);
        child.on('close', resolve);
      } finally {
        stdio.forEach(fd => closeSync(fd));
      }
    });
    return { status, stdout: readFileSync(stdout, 'utf8'), stderr: readFileSync(stderr, 'utf8') };
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}
