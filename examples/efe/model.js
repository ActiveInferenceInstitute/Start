// =============================================================================
// GRIDWORLD CONSTANTS
// =============================================================================
export const GRID_SIZE = 10;
export const TEMPERATURE_CATEGORIES = ['Cold', 'Cool', 'Warm', 'Hot'];
export const PH_CATEGORIES = ['Acidic', 'Neutral', 'Basic'];

// =============================================================================
// MATHEMATICAL FUNCTIONS
// =============================================================================

/**
 * Entropy of a probability distribution
 *
 * Mathematical definition:
 *   H(P) = -Σ p(x) log₂ p(x)
 *
 * Properties:
 *   - H(P) ≥ 0 (non-negative)
 *   - H(P) = 0 when distribution is deterministic (one outcome has probability 1)
 *   - H(P) is maximized for uniform distribution
 *   - Units: bits (using log base 2)
 *
 * @param {number[]} probs - Array of probabilities (must sum to 1)
 * @returns {number} Entropy in bits
 */
export const entropy = (probs) => {
  if (!Array.isArray(probs) || probs.length === 0) {
    console.warn('entropy: invalid input, returning 0');
    return 0;
  }

  let h = 0;
  for (const p of probs) {
    if (p > 0) {
      h -= p * Math.log2(p);
    }
  }

  // Validation: entropy should be non-negative
  if (h < 0) {
    console.warn('entropy: computed negative value, clamping to 0', h);
    return 0;
  }

  return h;
};

/**
 * KL Divergence (Kullback-Leibler divergence) between two probability distributions
 *
 * Mathematical definition:
 *   D_KL[P || Q] = Σ p(x) log₂(p(x) / q(x))
 *
 * Properties:
 *   - D_KL[P || Q] ≥ 0 (non-negative, Gibbs' inequality)
 *   - D_KL[P || Q] = 0 if and only if P = Q
 *   - Not symmetric: D_KL[P || Q] ≠ D_KL[Q || P] in general
 *   - Units: bits (using log base 2)
 *
 * Interpretation:
 *   Measures the "distance" from distribution Q to distribution P.
 *   In our context: measures how far predicted outcome P(o|a) is from preference C(o).
 *
 * @param {number[]} p - First probability distribution (target)
 * @param {number[]} q - Second probability distribution (reference)
 * @returns {number} KL divergence in bits, or Infinity if undefined
 */
export const klDivergence = (p, q) => {
  if (!Array.isArray(p) || !Array.isArray(q) || p.length !== q.length) {
    console.warn('klDivergence: invalid input dimensions', { pLength: p?.length, qLength: q?.length });
    return Infinity;
  }

  let kl = 0;
  for (let i = 0; i < p.length; i++) {
    if (p[i] > 0) {
      if (q[i] <= 0) {
        // KL divergence is undefined when q[i] = 0 but p[i] > 0
        return Infinity;
      }
      kl += p[i] * Math.log2(p[i] / q[i]);
    }
  }

  // Validation: KL divergence should be non-negative
  if (kl < -1e-10) {
    console.warn('klDivergence: computed negative value (numerical error)', kl);
    return Math.max(0, kl);
  }

  return kl;
};

/**
 * Normalize probability distribution
 */
export const normalize = (probs) => {
  const sum = probs.reduce((a, b) => a + b, 0);
  if (sum === 0) return probs.map(() => 1 / probs.length);
  return probs.map(p => p / sum);
};

/**
 * Gaussian probability density function (for preference distributions)
 */
export const gaussianPDF = (x, mu, sigma) => {
  if (sigma <= 0) return 0;
  const coef = 1 / (sigma * Math.sqrt(2 * Math.PI));
  const exponent = -0.5 * Math.pow((x - mu) / sigma, 2);
  return coef * Math.exp(exponent);
};

/**
 * Convert continuous preference to discrete category distribution
 */
export const preferenceToCategoryDist = (categories, mu, sigma) => {
  const n = categories.length;
  const probs = [];
  const step = 1.0 / n;

  for (let i = 0; i < n; i++) {
    const center = (i + 0.5) * step;
    const density = gaussianPDF(center, mu, sigma);
    probs.push(density);
  }

  return normalize(probs);
};

// =============================================================================
// GRIDWORLD DATA STRUCTURES
// =============================================================================

/**
 * Generate random gridworld with Temperature and pH values
 */
export const generateGridworld = () => {
  const grid = [];
  for (let row = 0; row < GRID_SIZE; row++) {
    const gridRow = [];
    for (let col = 0; col < GRID_SIZE; col++) {
      gridRow.push({
        row,
        col,
        temperature: TEMPERATURE_CATEGORIES[Math.floor(Math.random() * TEMPERATURE_CATEGORIES.length)],
        pH: PH_CATEGORIES[Math.floor(Math.random() * PH_CATEGORIES.length)],
      });
    }
    grid.push(gridRow);
  }
  return grid;
};

/**
 * Initialize agent beliefs (high uncertainty for all tiles)
 */
export const initializeBeliefs = () => {
  const beliefs = {};
  for (let row = 0; row < GRID_SIZE; row++) {
    for (let col = 0; col < GRID_SIZE; col++) {
      const key = `${row},${col}`;
      // Uniform distribution = maximum uncertainty
      beliefs[key] = {
        temperature: TEMPERATURE_CATEGORIES.map(() => 1 / TEMPERATURE_CATEGORIES.length),
        pH: PH_CATEGORIES.map(() => 1 / PH_CATEGORIES.length),
      };
    }
  }
  return beliefs;
};

/**
 * Update beliefs after observing a tile
 */
export const updateBeliefs = (tile, beliefs) => {
  const key = `${tile.row},${tile.col}`;
  const newBeliefs = { ...beliefs };

  // Update to certain belief (observed value)
  newBeliefs[key] = {
    temperature: TEMPERATURE_CATEGORIES.map(cat => cat === tile.temperature ? 1 : 0),
    pH: PH_CATEGORIES.map(cat => cat === tile.pH ? 1 : 0),
  };

  return newBeliefs;
};

/**
 * Get tile at position
 */
export const getTile = (gridworld, row, col) => {
  if (row < 0 || row >= GRID_SIZE || col < 0 || col >= GRID_SIZE) return null;
  return gridworld[row][col];
};

/**
 * Predict outcome of action (which tile will be visited)
 */
export const predictOutcome = (action, agentPos, gridworld) => {
  let newRow = agentPos.row;
  let newCol = agentPos.col;

  if (action === 'Up') newRow = Math.max(0, agentPos.row - 1);
  else if (action === 'Down') newRow = Math.min(GRID_SIZE - 1, agentPos.row + 1);
  else if (action === 'Left') newCol = Math.max(0, agentPos.col - 1);
  else if (action === 'Right') newCol = Math.min(GRID_SIZE - 1, agentPos.col + 1);
  // Stay: no change

  return getTile(gridworld, newRow, newCol);
};

// =============================================================================
// EFE COMPUTATION
// =============================================================================

/**
 * Expected negative log preference in bits. Each positive prediction needs
 * preference support. Zero-mass predictions contribute zero even if C is zero.
 */
export const preferenceCost = (prediction, preference) => {
  if (prediction.length !== preference.length) throw new RangeError('outcome dimensions differ');
  return prediction.reduce((sum, mass, i) => {
    if (mass === 0) return sum;
    return preference[i] === 0 ? Infinity : sum - mass * Math.log2(preference[i]);
  }, 0);
};

// Conditional independence of temperature and pH makes the two costs additive.
export const computePragmaticValue = (predictedTile, beliefs, preferences, tileKey) => {
  if (!predictedTile) {
    console.warn('computePragmaticValue: invalid tile');
    return Infinity;
  }

  // Get current belief distribution for the tile
  // If tile hasn't been visited, use uniform distribution (maximum uncertainty)
  const tempBelief = beliefs[tileKey]?.temperature ||
    TEMPERATURE_CATEGORIES.map(() => 1 / TEMPERATURE_CATEGORIES.length);
  const pHBelief = beliefs[tileKey]?.pH ||
    PH_CATEGORIES.map(() => 1 / PH_CATEGORIES.length);

  // Convert continuous Gaussian preferences to discrete category distributions
  const tempPreference = preferenceToCategoryDist(
    TEMPERATURE_CATEGORIES,
    preferences.temperature.mu,
    preferences.temperature.sigma
  );
  const pHPreference = preferenceToCategoryDist(
    PH_CATEGORIES,
    preferences.pH.mu,
    preferences.pH.sigma
  );

  return preferenceCost(tempBelief, tempPreference) + preferenceCost(pHBelief, pHPreference);
};

/**
 * Compute epistemic value (expected information gain) for an action
 *
 * Mathematical definition:
 *   I(S;O | a) = H(S | a) - E_o H(S | o,a)
 *
 * In our implementation:
 *   - H[P(s)] = current entropy of beliefs about the tile
 *   - H[P(s|o,a)] = entropy after observing the tile (becomes 0, perfect certainty)
 *   - Epistemic value = current entropy (information gain from perfect observation)
 *
 * Interpretation:
 *   Higher epistemic value = more information will be gained
 *   The agent wants to maximize this value (exploration).
 *
 * @param {string} action - Action to evaluate
 * @param {Object} agentPos - Current agent position {row, col}
 * @param {Object} beliefs - Current belief distributions for all tiles
 * @param {Array} gridworld - The gridworld environment
 * @returns {number} Epistemic value (information gain in bits)
 */
export const computeEpistemicValue = (action, agentPos, beliefs, gridworld) => {
  const predictedTile = predictOutcome(action, agentPos, gridworld);
  if (!predictedTile) {
    console.warn('computeEpistemicValue: invalid action outcome');
    return 0;
  }

  const tileKey = `${predictedTile.row},${predictedTile.col}`;

  // Get current belief distributions (uncertainty before observation)
  // If tile hasn't been visited, use uniform distribution (maximum uncertainty)
  const currentTempBelief = beliefs[tileKey]?.temperature ||
    TEMPERATURE_CATEGORIES.map(() => 1 / TEMPERATURE_CATEGORIES.length);
  const currentPHBelief = beliefs[tileKey]?.pH ||
    PH_CATEGORIES.map(() => 1 / PH_CATEGORIES.length);

  // Current entropy (uncertainty) = H[P(s)]
  const tempEntropy = entropy(currentTempBelief);
  const pHEntropy = entropy(currentPHBelief);
  const currentEntropy = tempEntropy + pHEntropy;

  // After observing the tile, beliefs become certain (entropy = 0)
  // H[P(s|o,a)] = 0 (perfect certainty)
  const futureEntropy = 0;

  // Information gain = reduction in entropy
  // This is the expected information gain from taking the action
  const epistemic = currentEntropy - futureEntropy;

  // Validation
  if (epistemic < 0 || !isFinite(epistemic)) {
    console.warn('computeEpistemicValue: invalid result', { currentEntropy, epistemic });
    return Math.max(0, epistemic);
  }

  return epistemic;
};

/**
 * Compute EFE for an action
 */
export const computeEFE = (action, agentPos, beliefs, preferences, gridworld) => {
  const predictedTile = predictOutcome(action, agentPos, gridworld);
  if (!predictedTile) return { efe: Infinity, pragmatic: Infinity, epistemic: 0 };

  const tileKey = `${predictedTile.row},${predictedTile.col}`;
  const pragmatic = computePragmaticValue(predictedTile, beliefs, preferences, tileKey);
  const epistemic = computeEpistemicValue(action, agentPos, beliefs, gridworld);

  // Perfect observation gives I(S;O | a) = H(O | a). Subtract
  // information exactly once. Here G equals outcome KL up to roundoff.
  const efe = pragmatic - epistemic;

  return { efe, pragmatic, epistemic };
};

/**
 * Compute action posterior from EFE and prior using softmax
 * P(a) = softmax(log(P_prior(a)) - β * EFE(a))
 * where β is a temperature parameter (inverse temperature)
 *
 * This ensures that actions with non-zero prior get non-zero posterior probability
 * (unless EFE is infinite, which we handle separately)
 *
 * Uses log-space computation for numerical stability (log-sum-exp trick)
 */
export const computeActionPosterior = (actions, efeValues, actionPrior, beta = 1.0) => {
  // Compute logits in log-space: log(prior) - β * EFE
  const logits = actions.map((action, i) => {
    const prior = actionPrior[action] || 0;
    const efe = efeValues[i].efe;

    // If prior is zero, logit is -Infinity (posterior will be 0)
    if (prior <= 0) return -Infinity;

    // Handle infinite EFE (should not happen, but safety check)
    if (!isFinite(efe)) return -Infinity;

    // Logit: log(prior) - β * EFE
    // Lower EFE = higher logit = higher probability
    return Math.log(prior) - beta * efe;
  });

  // Find maximum logit for numerical stability (log-sum-exp trick)
  const finiteLogits = logits.filter(x => isFinite(x));
  if (finiteLogits.length === 0) {
    // All actions have zero prior or infinite EFE - return uniform
    return actions.map(() => 1 / actions.length);
  }

  const maxLogit = Math.max(...finiteLogits);

  // Compute exp(logit_i - maxLogit) for numerical stability, then normalize
  const unnormalized = logits.map(logit => {
    if (!isFinite(logit)) return 0;
    return Math.exp(logit - maxLogit);
  });

  const sum = unnormalized.reduce((a, b) => a + b, 0);

  // Normalize to get proper probability distribution
  if (sum === 0 || !isFinite(sum)) {
    // Fallback: uniform distribution
    return actions.map(() => 1 / actions.length);
  }

  const posterior = unnormalized.map(p => p / sum);

  // Validation: ensure probabilities sum to 1 (within floating point precision)
  const posteriorSum = posterior.reduce((a, b) => a + b, 0);
  if (Math.abs(posteriorSum - 1.0) > 1e-10) {
    // Renormalize if needed
    return posterior.map(p => p / posteriorSum);
  }

  return posterior;
};

/**
 * Sample action from posterior distribution
 */
export const sampleAction = (actions, posterior) => {
  const rand = Math.random();
  let cumsum = 0;
  for (let i = 0; i < actions.length; i++) {
    cumsum += posterior[i];
    if (rand <= cumsum) {
      return actions[i];
    }
  }
  return actions[actions.length - 1];
};
