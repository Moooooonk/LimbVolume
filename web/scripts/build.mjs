import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = fileURLToPath(new URL('..', import.meta.url));
const target = path.join(root, 'dist');
const three = path.join(root, 'node_modules', 'three');
const info = JSON.parse(await readFile(path.join(three, 'package.json'), 'utf8'));
if (info.version !== '0.180.0') throw new Error(`Expected three 0.180.0; found ${info.version}`);
await mkdir(path.join(target, 'vendor', 'three'), { recursive: true });
await cp(path.join(root, 'src'), target, { recursive: true });
for (const item of ['build/three.module.js', 'build/three.core.js', 'examples/jsm/loaders/OBJLoader.js', 'examples/jsm/controls/OrbitControls.js', 'LICENSE']) {
  const destination = path.join(target, 'vendor', 'three', item);
  await mkdir(path.dirname(destination), { recursive: true });
  await cp(path.join(three, item), destination);
}
await writeFile(path.join(target, 'build-info.json'), JSON.stringify({ three: info.version, app: '0.1.0' }, null, 2) + '\n');
console.log(`Built local static assets: ${target}`);
