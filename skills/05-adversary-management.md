<!-- version 1.1 -->
# METEORSTORM Function 05: Adversary Management

## Task: count first, then the six steps

**Count recurrence.** "The elements that appear in the most threats, the most paths, and the most detections are where the adversary keeps having to go. ... Run Function 05 first and you harden by intuition; run it last and you harden by evidence." "The next measure this platform needs is not chosen by which threat is scariest, it is chosen by counting." No counting method or threshold is published.

1. **LAYER** AN.
2. **Identify the resiliency goal.** "Choose by what the measure changes about the attack, not by how important it feels." Exactly one goal:

   | Goal | What the measure does |
   |---|---|
   | Anticipate | "removes the opportunity before the adversary acts" |
   | Withstand | "the mission continues while the attack is under way" |
   | Recover | "restores a known-good state afterwards" |
   | Adapt | "changes the platform so the same path does not work twice" |

   SOURCE is observable or synthetic. Measures are enumerated prospectively, which makes coverage auditable.
3. **TAG** RES.
4. **ORDINAL.** "Each measure keeps the ordinal of the chain it closes." Taken from the running register and never renumbered.
5. **TRE.**
   - "One enumerated platform element the measure protects, and it is the same element the AN-THR this measure counters names as its TOE ... One element, never a list, and never a 'primary' among several. The wider chain the protection reaches is written in the description."
   - Any structural layer, PCE included.
   - Then run the lifecycle test on that element:

   | Lifecycle | Means | Where the measure goes |
   |---|---|---|
   | reachable | Changeable now | Applied to the element directly |
   | through | Fixed in itself, but reachable through something you control | A compensating control on the path to it |
   | fixed | Fixed for its service life | "A requirement for the next build. It cannot be installed on what is flying." |

6. **DESCRIPTION.** The measure, its goal, the AN-ATT and AN-THR it counters, and the source citation. Record the cadence:

   | Cadence | Means |
   |---|---|
   | in-force | Installed, or installable this quarter |
   | phased | Part now, part next build |
   | next-build | Cannot be installed on the flying platform |

   "Anything not in force must name a compensating control or a recorded residual risk. Coverage you cannot install is not coverage."
   - A compensating control names the element it is applied to.
   - A residual risk names its owner and what closes it.
   - Where the cadence is in-force, both are empty, "and that emptiness is a statement".

**Then repeat** until "every enumerated path carries a measure or a recorded residual risk".

**Coverage walk:** "a reviewer walks the four paths and asks whether each carries a measure or an accepted residual risk, not whether each has already been tested."

**One measure per ordinal:** "Splitting the measure into an operations entry and an engineering entry would put two measures on one ordinal and break the property the whole week rests on."

## What the program does
Send one resilience measure in the form. The program takes the ORDINAL and the TRE from the chain, writes the recurrence count, and names the AN-THR and the AN-ATT that the measure counters. Give the part of Satellite Operations and the part of Satellite Design and Engineering in the same measure.
