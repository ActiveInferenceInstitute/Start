# How sensory precision shapes perception

This 20-minute lab uses START's Gaussian perception simulator. You will need
basic familiarity with means and variances. Open `examples/vfe/vfe-compiled.html`
from a local checkout in a browser. The bundled example needs no provider account,
build step, or network access. [Simulator files and controls](https://github.com/ActiveInferenceInstitute/Start/blob/52f1180982f68fc0c3a70f05e4e66039f92f2136/examples/vfe/README.md)

## Learning objectives

- Calculate the posterior mean and standard deviation from a Gaussian prior,
  an observation, and two precisions.
- Predict how changing sensory precision affects the posterior mean and width
  when the prior and observation stay fixed.
- Explain the difference between changing a belief and changing the model's
  evidence for a fixed observation.

## Learner plan

1. **Calculate the reference posterior (5 min).** Set the observation to `2.0`,
   prior mean to `0.0`, prior precision to `1.0`, and sensory precision to `2.0`.
   Leave **Override optimal belief** off. Add the precisions to find posterior
   precision. Divide the precision-weighted sum of the prior mean and
   observation by that total to find the posterior mean. Compare both the mean
   and standard deviation with **Probability Distributions**.
2. **Change the observation model (5 min).** Raise sensory precision to `4.0`
   while holding the other values fixed. Predict the change in the mean and
   standard deviation before moving the slider. Record both numbers.
3. **Change the belief alone (5 min).** Restore sensory precision to `2.0`.
   In **Manual Exploration**, enable **Override optimal belief** and set the
   manual mean to `1.0`. Compare free energy and surprise with the automatic
   posterior. The simulator holds the belief's standard deviation fixed in
   manual mode, so only its mean changes.
4. **Explain the observations (5 min).** Use your measurements to explain
   why the belief follows a more precise observation more strongly and why
   surprise stays fixed when you move only the manual mean.

## Check your results

| Setting | Belief mean | Belief standard deviation | Free energy minus surprise |
| --- | ---: | ---: | ---: |
| Sensory precision 2, automatic | 1.333 | 0.577 | 0.000 |
| Sensory precision 4, automatic | 1.600 | 0.447 | 0.000 |
| Sensory precision 2, manual mean 1 | 1.000 | 0.577 | 0.167 |

At precision `4`, the likelihood contributes `4/5` of the weight in the
posterior mean, compared with `2/3` at precision `2`. When only the manual mean
moves, neither the prior nor the likelihood changes. Surprise remains
approximately `2.455` for those inputs. The extra free energy is the KL
divergence from the manual belief to the exact posterior. In this case the
variances match, so the gap is `0.5 × 3 × (1 - 4/3)² = 1/6`.

## Continue to discrete perception

For a second Gaussian example, use a fresh set of inputs. Predict how increasing
sensory precision will change the posterior mean and standard deviation, then
calculate both at each precision. [Gaussian transfer exercise and rubric](https://github.com/ActiveInferenceInstitute/aii-active-inference-skills/blob/v0.2.0/evidence/learning-v02/README.md#give-the-exercise-before-the-answers)

Then compare what changes when the sensor reports a category instead of a
continuous observation. [Active Inference Skills learning path (v0.2.0)](https://github.com/ActiveInferenceInstitute/aii-active-inference-skills/blob/v0.2.0/docs/guides/learning-paths.md#from-perception-to-policy-selection)

## Glossary

| Term | Meaning in the lab |
| --- | --- |
| Prior | Distribution over the hidden state before conditioning on the observation. |
| Likelihood | Observation density conditional on a candidate hidden state. |
| Precision | Inverse variance. Larger sensory precision means less observation noise in the model. |
| Posterior | Distribution over the hidden state after conditioning on the observation. |
| Surprise | Negative log marginal observation density under the generative model. |
| Variational free energy | Surprise plus the KL divergence from a proposed belief to the exact posterior. |
