// =============================================================================
// MATHEMATICAL FUNCTIONS (with validation)
// =============================================================================

/**
 * Gaussian probability density function
 * p(x|μ,σ) = (1/(σ√(2π))) · exp(-½((x-μ)/σ)²)
 */
export const gaussianPDF = (x, mu, sigma) => {
  if (sigma <= 0) return 0;
  const coef = 1 / (sigma * Math.sqrt(2 * Math.PI));
  const exponent = -0.5 * Math.pow((x - mu) / sigma, 2);
  return coef * Math.exp(exponent);
};

/**
 * KL Divergence between two Gaussians: D_KL[N(μ_q,σ_q) || N(μ_p,σ_p)]
 *
 * Formula: log(σₚ/σᵩ) + (σᵩ² + (μᵩ - μₚ)²)/(2σₚ²) - ½
 *
 * Derivation:
 *   D_KL = ∫ Q(s) log(Q(s)/P(s)) ds
 *        = E_Q[log Q(s)] - E_Q[log P(s)]
 *        = -H(Q) - E_Q[log P(s)]
 *
 *   For Gaussians:
 *   -H(Q) = -½(1 + log(2πσᵩ²))
 *   E_Q[log P(s)] = -½log(2πσₚ²) - E_Q[(s-μₚ)²]/(2σₚ²)
 *                 = -½log(2πσₚ²) - (σᵩ² + (μᵩ-μₚ)²)/(2σₚ²)
 */
export const klDivergence = (mu_q, sigma_q, mu_p, sigma_p) => {
  if (sigma_q <= 0 || sigma_p <= 0) return Infinity;

  const logRatio = Math.log(sigma_p / sigma_q);
  const varianceTerm = sigma_q * sigma_q;
  const meanDiffSq = Math.pow(mu_q - mu_p, 2);
  const denominator = 2 * sigma_p * sigma_p;

  return logRatio + (varianceTerm + meanDiffSq) / denominator - 0.5;
};

/**
 * Expected Negative Log Likelihood: E_Q[-log P(o|s)]
 *
 * Where P(o|s) = N(o; s, σₒ²) means "observation o given state s"
 *
 * Formula: ½log(2π) + log(σₒ) + (σᵩ² + (μᵩ - o)²)/(2σₒ²)
 *
 * Derivation:
 *   -log P(o|s) = ½log(2π) + log(σₒ) + (o-s)²/(2σₒ²)
 *
 *   E_Q[(o-s)²] = E_Q[o² - 2os + s²]
 *               = o² - 2o·μᵩ + E_Q[s²]
 *               = o² - 2o·μᵩ + (σᵩ² + μᵩ²)
 *               = (o - μᵩ)² + σᵩ²
 */
export const negLogLikelihood = (o, mu_q, sigma_q, sigma_o) => {
  if (sigma_o <= 0 || sigma_q < 0) return Infinity;

  const constTerm = 0.5 * Math.log(2 * Math.PI);
  const logSigma = Math.log(sigma_o);
  const predErrorSq = Math.pow(mu_q - o, 2);
  const varianceTerm = sigma_q * sigma_q;
  const denominator = 2 * sigma_o * sigma_o;

  return constTerm + logSigma + (varianceTerm + predErrorSq) / denominator;
};

/**
 * Compute optimal Bayesian posterior (minimizes Free Energy)
 *
 * Posterior P(s|o) ∝ P(o|s)·P(s)
 *
 * For Gaussians, this gives:
 *   πᵩ = πₚ + πₒ                           [precisions add]
 *   μᵩ = (πₚ·μₚ + πₒ·o) / (πₚ + πₒ)        [precision-weighted mean]
 *   σᵩ = 1/√πᵩ
 */
export const computeOptimalPosterior = (o, mu_p, pi_p, pi_o) => {
  if (pi_p <= 0 || pi_o <= 0) return { mu_q: o, sigma_q: 1, pi_q: 1 };

  const pi_q = pi_p + pi_o;
  const mu_q = (pi_p * mu_p + pi_o * o) / pi_q;
  const sigma_q = 1 / Math.sqrt(pi_q);

  return { mu_q, sigma_q, pi_q };
};

/**
 * Surprise (Negative Log Evidence): -log P(o)
 *
 * P(o) = ∫ P(o|s)P(s) ds = N(o; μₚ, σₚ² + σₒ²)
 *
 * This is the convolution of two Gaussians.
 *
 * Formula: ½log(2π(σₚ² + σₒ²)) + (o - μₚ)²/(2(σₚ² + σₒ²))
 *
 * IMPORTANT: Surprise depends ONLY on:
 *   - observation (o)
 *   - prior mean (μₚ)
 *   - prior variance (σₚ²)
 *   - observation variance (σₒ²)
 *
 * Surprise does NOT depend on the posterior Q(s) or μᵩ.
 * Therefore, Surprise remains constant when manually adjusting μᵩ in manual mode.
 * This is mathematically correct: Surprise measures how unexpected the observation
 * is under the generative model, independent of our beliefs about the hidden state.
 */
export const computeSurprise = (o, mu_p, sigma_p, sigma_o) => {
  const totalVariance = sigma_p * sigma_p + sigma_o * sigma_o;
  const constTerm = 0.5 * Math.log(2 * Math.PI * totalVariance);
  const predErrorSq = Math.pow(o - mu_p, 2);

  return constTerm + predErrorSq / (2 * totalVariance);
};

/**
 * Compute F at arbitrary μᵩ (for landscape plot)
 */
export const computeFAtMu = (mu_q, sigma_q, o, mu_p, sigma_p, sigma_o) => {
  const complexity = klDivergence(mu_q, sigma_q, mu_p, sigma_p);
  const negAccuracy = negLogLikelihood(o, mu_q, sigma_q, sigma_o);
  return { complexity, negAccuracy, freeEnergy: complexity + negAccuracy };
};
