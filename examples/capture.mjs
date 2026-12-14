/** Encode the same PNG inputs used by the two Playwright demonstrations.
 * Each dashboard provides its own locked native modules.
 */
import { createWriteStream } from 'node:fs';
import { mkdir, mkdtemp, rename, rm } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath } from 'node:url';

export async function updateSlider(page, slider, value) {
  // Direct el.value writes can move the browser control without updating React.
  await slider.fill(String(value));
  await page.waitForTimeout(300); // let the dashboard's CSS transitions settle
}

export async function captureScreenshot(page, frames) {
  frames.push(await page.screenshot({ fullPage: true, type: 'png' }));
}

export function makeGifWriter(GIFEncoder, createCanvas, loadImage) {
  return async function writeGif(frames, outputPath, fps = 8) {
    if (!frames.length) throw new Error('A GIF needs at least one frame');
    if (!Number.isFinite(fps) || fps <= 0) throw new RangeError('Invalid frame rate');

    const first = await loadImage(frames[0]);
    const { width, height } = first;
    const context = createCanvas(width, height).getContext('2d');
    const encoder = new GIFEncoder(width, height);
    async function* pixels() {
      for (const [i, frame] of frames.entries()) {
        const image = i === 0 ? first : await loadImage(frame);
        // A collapsed section may leave part of the previous screenshot exposed.
        context.fillStyle = 'white';
        context.fillRect(0, 0, width, height);
        const scale = Math.min(1, width / image.width, height / image.height);
        context.drawImage(image, 0, 0, image.width * scale, image.height * scale);
        yield context.getImageData(0, 0, width, height).data;
      }
    }

    const dir = dirname(outputPath);
    await mkdir(dir, { recursive: true });
    const scratch = await mkdtemp(join(dir, '.encoding-'));
    const pending = join(scratch, 'capture.gif');
    try {
      await pipeline(
        pixels(),
        encoder.createWriteStream({ repeat: 0, delay: 1000 / fps, quality: 10 }),
        createWriteStream(pending, { flags: 'wx' }),
      );
      // A broken frame must leave any previous successful animation intact.
      await rename(pending, outputPath);
    } finally {
      await rm(scratch, { recursive: true, force: true });
    }
  };
}

/** Start each named scenario from a fresh dashboard and keep its PNGs in memory. */
export async function captureScenarios({ chromium, html, writeGif, scenarios }) {
  const selected = process.argv.slice(2);
  const names = selected.length ? selected : Object.keys(scenarios);
  for (const name of names) {
    if (!Object.hasOwn(scenarios, name)) throw new Error(`Unknown scenario: ${name}`);
  }
  const browser = await chromium.launch({ channel: 'chromium' });
  try {
    const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
    for (const name of names) {
      const frames = [];
      const snap = () => captureScreenshot(page, frames);
      const move = async (slider, value) => {
        await updateSlider(page, slider, value);
        await snap();
      };
      const click = async (locator, options) => {
        await locator.click(options);
        await page.waitForTimeout(300);
        await snap();
      };
      await page.goto(html.href, { waitUntil: 'networkidle' });
      const sliders = page.locator('input[type="range"]');
      await sliders.first().waitFor();
      await snap();
      await scenarios[name]({ page, sliders, click, move, snap });
      if (frames.length < 2) throw new Error(`No interaction captured for ${name}`);
      const target = fileURLToPath(new URL(`gifs/${name}.gif`, html));
      await writeGif(frames, target);
      console.log(`${name}: ${frames.length} frames written to ${target}`);
    }
  } finally {
    await browser.close();
  }
}
