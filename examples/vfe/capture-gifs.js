import { chromium } from 'playwright';
import GIFEncoder from 'gifencoder';
import { createCanvas, loadImage } from 'canvas';
import { captureScenarios, makeGifWriter, updateSlider } from '../capture.mjs';

const section = (page, name) => page.getByRole('button', { name });

async function enableManual(page, click) {
  await click(section(page, /^Manual Exploration/));
  await click(page.getByRole('checkbox', { name: 'Override optimal belief' }));
}

const scenarios = {
  async 'slider-demo'({ sliders, move }) {
    // Observation, prior mean and sensory precision respectively.
    for (const [index, start, end, steps] of [[0, -2, 2, 10], [2, -1.5, 1.5, 8], [1, 0.5, 4.5, 8]]) {
      for (let i = 0; i <= steps; i++) {
        await move(sliders.nth(index), start + (end - start) * i / steps);
      }
    }
  },

  async 'sections-demo'({ page, click }) {
    for (const name of [/^Prediction Errors/, /^Free Energy Landscape/, /^Validation Checks/, /^All Parameters/]) {
      await click(section(page, name));
      await click(section(page, name));
    }
  },

  async 'manual-mode-demo'({ page, sliders, click, move }) {
    await enableManual(page, click);
    for (let i = 0; i <= 20; i++) {
      await move(sliders.last(), 3 - Math.abs(10 - i) / 5);
    }
  },

  async 'parameter-combinations'({ page, sliders, snap }) {
    // Observation, sensory precision, prior mean and prior precision.
    for (const values of [[0, 1, 0, 1], [3, 5, 0, 1], [0, 1, 2, 5], [-2, 2, 1, 2]]) {
      for (const [index, value] of values.entries()) {
        await updateSlider(page, sliders.nth(index), value);
      }
      for (let i = 0; i < 3; i++) await snap();
    }
  },

  async 'full-demo'({ page, sliders, click, move }) {
    await click(section(page, /^Prediction Errors/));
    for (let i = 0; i <= 8; i++) await move(sliders.first(), i * 3 / 8 - 1.5);
    await enableManual(page, click);
    for (let i = 0; i <= 8; i++) await move(sliders.last(), 1.5 + i / 8);
  },
};

await captureScenarios({
  chromium,
  html: new URL('./vfe-compiled.html', import.meta.url),
  writeGif: makeGifWriter(GIFEncoder, createCanvas, loadImage),
  scenarios,
});
