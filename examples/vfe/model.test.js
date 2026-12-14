import assert from 'node:assert/strict';
import test from 'node:test';
import { computeSurprise, computeFAtMu, computeOptimalPosterior, klDivergence } from './model.js';

test('varying q changes the bound by the posterior KL with fixed evidence', () => {
  for (const [o, mu, sp, so] of [[1, 0, 1, 1], [-2, 1, 0.5, 2], [0, 0, 0.1, 0.2]]) {
    const surprise = computeSurprise(o, mu, sp, so);
    const opt = computeOptimalPosterior(o, mu, 1 / sp ** 2, 1 / so ** 2);
    for (const shift of [0, -1, 2]) {
      const q = opt.mu_q + shift;
      const { freeEnergy } = computeFAtMu(q, opt.sigma_q, o, mu, sp, so);
      const gap = klDivergence(q, opt.sigma_q, opt.mu_q, opt.sigma_q);
      assert.ok(Math.abs(freeEnergy - surprise - gap) < 1e-10);
      assert.equal(gap > 1e-10, shift !== 0);
    }
  }
});
