// Run from an example directory so each lockfile supplies its own native modules.
import assert from 'node:assert/strict';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

const local = createRequire(join(process.cwd(), 'package.json'));

test('gifencoder and the dashboard resolve the same native Canvas', () => {
  const lock = local('./package-lock.json');
  assert.deepEqual(Object.keys(lock.packages).filter(name => name.endsWith('/canvas')),
    ['node_modules/canvas']);
  const fromEncoder = createRequire(local.resolve('gifencoder'));
  assert.equal(fromEncoder.resolve('canvas'), local.resolve('canvas'));
});

test('two PNG frames produce a looping GIF in a clean directory', async t => {
  const { makeGifWriter } = await import('./capture.mjs');
  const { createCanvas, loadImage } = local('canvas');
  const writeGif = makeGifWriter(local('gifencoder'), createCanvas, loadImage);
  const dir = await mkdtemp(join(tmpdir(), 'start-capture-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const target = join(dir, 'gifs', 'example.gif');
  const frames = ['#ffffff', '#cc0000'].map(color => {
    const canvas = createCanvas(32, 16);
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 32, 16);
    return canvas.toBuffer('image/png');
  });
  await writeGif(frames, target, 10);
  const bytes = await readFile(target);
  assert.equal(bytes.toString('ascii', 0, 6), 'GIF89a');
  assert.equal(bytes.readUInt16LE(6), 32);
  assert.equal(bytes.readUInt16LE(8), 16);
  assert.ok(bytes.includes('NETSCAPE2.0'));
  // In this solid-color fixture each frame has its own 100 ms control block.
  const controls = [...bytes.toString('latin1').matchAll(/\x21\xf9\x04.\x0a\x00..\x2c/gs)];
  assert.equal(controls.length, 2);
  assert.equal(bytes.at(-1), 0x3b);
  await assert.rejects(writeGif([], target), /frame/i);
  await assert.rejects(writeGif([frames[0], Buffer.from('invalid')], target));
  assert.deepEqual(await readFile(target), bytes);
  assert.deepEqual(await readdir(join(dir, 'gifs')), ['example.gif']);
});
