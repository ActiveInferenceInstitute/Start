// The browser exercises the committed application. The reference calculation
// uses only the declared initial distributions and does not import model.js.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import test from 'node:test';
import { pathToFileURL } from 'node:url';
import { captureScreenshot, updateSlider } from './capture.mjs';

const local = createRequire(join(process.cwd(), 'package.json'));
const { chromium } = local('playwright');

// Independent uniform predictions under perfect observation give
// D_KL(uniform || preference) in bits for each categorical attribute.
function attributeRisk(count, mean) {
  const weights = Array.from({ length: count }, (_, i) =>
    Math.exp(-0.5 * (((i + 0.5) / count - mean) / 0.2) ** 2));
  const total = weights.reduce((a, b) => a + b);
  return weights.reduce((sum, w) => sum + Math.log2(total / (count * w)) / count, 0);
}

const cases = {
  'efe-build': {
    file: 'efe-compiled.html',
    values: [0.5, 0],
    reading: /EFE:\s*([\d.]+)/,
    reference: mean => (attributeRisk(4, mean) + attributeRisk(3, 0.5)).toFixed(3),
  },
  'vfe-build': {
    file: 'vfe-compiled.html',
    values: [2, -5],
    reading: /F = (\d+\.\d{6})/,
    // At the exact posterior F equals Gaussian surprise in nats.
    // The evidence variance is prior variance 1 plus sensory variance 1/2.
    reference: o => (0.5 * (Math.log(3 * Math.PI) + o ** 2 / 1.5)).toFixed(6),
  },
};

const scenario = cases[local('./package.json').name];
test('the capture slider changes the displayed energy as predicted', async t => {
  const browser = await chromium.launch({ channel: 'chromium' });
  t.after(() => browser.close());
  const page = await browser.newPage();
  await page.goto(pathToFileURL(join(process.cwd(), scenario.file)).href);
  const slider = page.locator('input[type=range]').first();
  const root = page.locator('#root');
  const frames = [];
  for (const [index, value] of scenario.values.entries()) {
    if (index) await updateSlider(page, slider, value);
    assert.equal(Number(await slider.inputValue()), value);
    const reading = (await root.innerText()).match(scenario.reading);
    assert.equal(reading?.[1], scenario.reference(value));
    await captureScreenshot(page, frames);
  }
  assert.notDeepEqual(frames[0], frames[1]);
});
