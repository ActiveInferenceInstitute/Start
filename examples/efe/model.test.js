import assert from 'node:assert/strict';
import test from 'node:test';
import {
  computeEFE, computeActionPosterior, sampleAction, preferenceCost, initializeBeliefs,
  updateBeliefs, preferenceToCategoryDist, TEMPERATURE_CATEGORIES, PH_CATEGORIES
} from './model.js';

const close = (x, y) => assert.ok(Math.abs(x - y) < 1e-10, `${x} != ${y}`);
const grid = Array.from({ length: 2 }, (_, row) =>
  Array.from({ length: 2 }, (_, col) => ({ row, col, temperature: 'Cool', pH: 'Neutral' })));
const pos = { row: 0, col: 0 };
const prefs = { temperature: { mu: 0.5, sigma: 0.2 }, pH: { mu: 0.5, sigma: 0.2 } };

test('12 equiprobable outcomes with flat preferences have exactly zero EFE', () => {
  const flat = { mu: 0.5, sigma: 1e9 };
  const v = computeEFE('Stay', pos, initializeBeliefs(), { temperature: flat, pH: flat }, grid);
  close(v.epistemic, Math.log2(12));
  close(v.efe, 0);
  close(v.pragmatic, v.epistemic);
});

test('independent enumeration agrees for nonuniform predictions and preferences', () => {
  const q = { temperature: [0, 0.1, 0.2, 0.7], pH: [0.1, 0.3, 0.6] };
  for (const sigma of [0.05, 0.2, 0.5]) {
    const c = { temperature: { mu: 0.2, sigma }, pH: { mu: 0.8, sigma } };
    const temp = preferenceToCategoryDist(TEMPERATURE_CATEGORIES, 0.2, sigma);
    const ph = preferenceToCategoryDist(PH_CATEGORIES, 0.8, sigma);
    let risk = 0, cost = 0, info = 0;
    for (const [i, a] of q.temperature.entries()) {
      for (const [j, b] of q.pH.entries()) {
        const mass = a * b;
        if (mass === 0) continue;
        const pref = temp[i] * ph[j];
        cost -= mass * Math.log2(pref);
        info -= mass * Math.log2(mass);
        risk += mass * Math.log2(mass / pref);
      }
    }
    const v = computeEFE('Up', pos, { '0,0': q }, c, grid);
    close(v.pragmatic, cost);
    close(v.epistemic, info);
    close(v.efe, risk);
    close(v.efe, v.pragmatic - v.epistemic);
  }
});

test('observing a tile removes its information gain and preserves action support', () => {
  const visited = updateBeliefs(grid[0][0], initializeBeliefs());
  const actions = ['Stay', 'Right', 'Down'];
  const vals = actions.map(a => computeEFE(a, pos, visited, prefs, grid));
  close(vals[0].epistemic, 0);
  close(vals[0].efe, vals[0].pragmatic);
  close(vals[1].epistemic, Math.log2(12));
  const p = computeActionPosterior(actions, vals, { Stay: 0.5, Right: 0.5, Down: 0 });
  close(p[2], 0);
  close(p[0] + p[1], 1);
  close(Math.log(p[1] / p[0]), vals[0].efe - vals[1].efe);
});

test('zero preference support matters only for predicted outcomes', () => {
  assert.equal(preferenceCost([0, 1], [0, 1]), 0);
  assert.equal(preferenceCost([0.5, 0.5], [0, 1]), Infinity);
  assert.throws(() => preferenceCost([1], [0.5, 0.5]), RangeError);
});

test('double subtraction would reverse which prediction is preferred', () => {
  const c = [0.85, 0.15];
  const score = q => preferenceCost(q, c) - preferenceCost(q, q);
  const uniform = [0.5, 0.5];
  const certain = [1, 0];
  assert.ok(score(certain) < score(uniform));
  assert.ok(score(certain) - preferenceCost(certain, certain) >
    score(uniform) - preferenceCost(uniform, uniform));
});

test('zero precision respects an unequal prior and empty support has no posterior', () => {
  const actions = ['Up', 'Right'];
  const g = [{ efe: 1 }, { efe: 0 }];
  const p = computeActionPosterior(actions, g, { Up: 0.9, Right: 0.1 }, 0);
  close(p[0], 0.9);
  close(p[1], 0.1);
  assert.equal(computeActionPosterior(actions, g, {}), null);
  assert.equal(computeActionPosterior(actions, [{ efe: Infinity }, g[1]], { Up: 1 }), null);
});

test('sampling skips unsupported actions even at interval endpoints', () => {
  const actions = ['Up', 'Right', 'Down', 'Left'];
  const p = [0, 0.25, 0.75, 0];
  assert.equal(sampleAction(actions, p, 0), 'Right');
  assert.equal(sampleAction(actions, p, 0.25), 'Down');
  assert.equal(sampleAction(actions, p, 1 - Number.EPSILON), 'Down');
  assert.throws(() => sampleAction(actions, null), RangeError);
});
