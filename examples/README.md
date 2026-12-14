# Explore expected and variational free energy

The examples answer different questions. The gridworld compares possible
actions before their outcomes are known. The perception example evaluates
a belief after observing a value.

| Demonstration | Try this | What to look for |
| --- | --- | --- |
| [Expected free energy](efe/README.md) | Move the temperature preference mean while keeping the grid unexplored. | The preference cost changes. The information gain stays fixed for a uniform prediction under perfect observation. The score is in bits. |
| [Variational free energy](vfe/README.md) | Open Manual Exploration, override the optimum and move the posterior mean. | Surprise stays fixed. The gap above surprise is the divergence from the exact posterior. The score is in nats. |

Open [the EFE page](efe/efe-compiled.html) or [the VFE page](vfe/vfe-compiled.html)
in a browser from a local checkout. Full styling requires the Tailwind CDN.
For reproducible builds, mathematical checks and generating GIFs, follow
the [technical guide](AGENTS.md).

## Adding an example

Give the model its own equations, assumptions, units and numerical tests.
Keep the browser entry point, lockfile and build instructions together.
Use the shared [capture helpers](capture.mjs) when recording interactions.
Link the example here and add its build checks to the technical guide.

[Start overview](../README.md)
