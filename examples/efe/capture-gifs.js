import { chromium } from 'playwright';
import GIFEncoder from 'gifencoder';
import { createCanvas, loadImage } from 'canvas';
import { captureScenarios, makeGifWriter } from '../capture.mjs';

const button = (page, name) => page.getByRole('button', { name });
const action = (page, name) => page.locator('div.cursor-pointer')
  .filter({ has: page.getByText(name, { exact: true }) });
const grid = page => page.locator('svg > g > path:first-of-type[style*="pointer"]');
const heatmap = page => button(page, /^Uncertainty Heatmap/).locator('..').locator('svg > g > rect');
const triangle = { position: { x: 6, y: 6 } };

const scenarios = {
  async 'preference-sliders'({ sliders, move }) {
    // The first pairs are the temperature and pH preference parameters.
    for (const [index, start, end, steps] of [[0, 0, 1, 8], [1, 0.05, 0.4, 6], [2, 0, 1, 8]]) {
      for (let i = 0; i <= steps; i++) {
        await move(sliders.nth(index), start + (end - start) * i / steps);
      }
    }
  },

  async 'action-execution'({ page, click }) {
    for (let i = 0; i < 5; i++) await click(button(page, 'Sample Action from Posterior'));
    for (const name of ['Up', 'Right', 'Down']) await click(action(page, name));
  },

  async 'tile-selection'({ page, click }) {
    // Use actual tile shapes. Earlier SVGs are icons and prior-weight bars.
    for (const index of [0, 12, 25, 38]) await click(grid(page).nth(index), triangle);
    for (const index of [1, 14, 27]) await click(heatmap(page).nth(index));
  },

  async 'action-prior'({ page, click, move }) {
    for (const name of ['Up', 'Down', 'Left', 'Right', 'Stay']) {
      const slider = page.getByLabel(`Prior weight for ${name}`);
      for (const value of [0, 0.5, 1]) await move(slider, value);
    }
    await click(button(page, 'Reset to equal movement weights'));
  },

  async 'posterior-demo'({ page, sliders, click, move }) {
    // Observe a tile, then leave it so the return has a different EFE.
    await click(action(page, 'Up'));
    await click(action(page, 'Right'));
    for (let i = 0; i <= 10; i++) await move(sliders.last(), i * 0.5);
  },

  async 'sections-demo'({ page, click }) {
    for (const name of [/^Action Prior/, /^Action Posterior/, /^Actions$/, /^EFE Equation/]) {
      await click(button(page, name));
      await click(button(page, name));
    }
  },

  async 'full-demo'({ page, sliders, click, move }) {
    await move(sliders.first(), 0.7);
    await click(grid(page).nth(22), triangle);
    await click(action(page, 'Right'));
    await click(action(page, 'Down'));
    await move(sliders.last(), 3);
    await click(button(page, 'Sample Action from Posterior'));
  },
};

await captureScenarios({
  chromium,
  html: new URL('./efe-compiled.html', import.meta.url),
  writeGif: makeGifWriter(GIFEncoder, createCanvas, loadImage),
  scenarios,
});
