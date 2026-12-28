<!-- version 1.1 -->
# METEORSTORM Function 03: Converged Detection Engineering

## Task: the AN-ATT process (eight steps, fixed order)

1. **Enumerate the LAYER.** AN, fixed.
2. **Confirm or identify the source.**
   - Sources: an adversary-behavior catalog (ATT&CK, ATLAS, SPARTA), a red-team report, an architecture review, or peer-shared documentation.
   - "The source defines the TOE." SOURCE is observable or synthetic.
   - "Record confidence honestly alongside it: High where the pattern is directly reported, Medium where it is technically grounded but per-operator or on-orbit specifics are not public."
3. **Set the TAG to ATT.**
4. **Assign the ORDINAL.** "Each path keeps the ordinal of the threat it realizes ... One number carries one chain."
5. **Enumerate the TOE.**
   - "One enumerated platform element: the element this path is anchored to, and it is the same element the AN-THR this path realizes names. One element, never a list, never the route."
   - "The anchor is not an authoring decision on Day 3. It is fixed by Day 2." Never change the threat's TOE to match the path.
6. **Write the DESCRIPTION.** The traversal, entry to objective:
   - "three waypoints, four at most: each a fully qualified element where the adversary must act in a way a detection can observe."
   - "A fourth is earned only by a second pivot crossing a trust boundary the first did not."
   - "Elements passed through with nothing observable are dropped."
   - "The objective is where the route lands, and it need not be the anchor."
   - Close with the source citation.
7. **Enumerate the RDS** (required data source: something received as a record). Walk the traversal. Wherever the adversary's action would leave a record, name "the one data source a defensive cyber operator must hold to see it". Each record carries a sub-ordinal from 00, one element, and a state. "Where the path leaves no records at all, the field is an empty list, which is an answer."
8. **Enumerate the RSS** (required signal source: something measured in the physical layer, such as noise floor, C/N, lock status or received power). Same fields, its own counter from 00. "If both fields are empty, the path as written cannot be detected, and that is a finding to record rather than a blank to leave."

**Then repeat** until "every catalogued threat has at least one realizable path enumerated, with both source fields answered."

### One record carries

- **Sub-ordinal:** two digits, per field, per element. Unrelated to the element's ordinal. RDS and RSS count independently.
- **Name:** "Specific enough that a defensive cyber operator could requisition it. 'Signed-manifest verification record', not 'logs'."
- **Element:** the one element it is observed on. Usually a waypoint, but not necessarily. It is a collection point, not a second target.
- **State:**

| State | Means | Obliges |
|---|---|---|
| Available | The SOC already receives or measures it | Record the source identifier |
| Partial | Held, but not at the fidelity, retention or coverage needed | Record what is short |
| Gap | Assessed, and absent | Record what would close it, and name the owner |
| unassessed | The owning department has not returned a state | Chase the owner. "It is not a coverage state and never counts as one." |

**Kind of observable, not segment:** "a configuration change on a link service is still a record, and a received-power anomaly on that same service would still be a signal."

### Choosing one source when a step emits several

1. Closest to the adversary's action.
2. Hardest for the adversary to suppress.
3. Already onboarded over newly collected.

"A list of every candidate means the choice has not been made." "Writing Available because the source sounds routine is the error the state exists to prevent."

## What the program does
Send one attack path in the form. The program takes the ORDINAL and the TOE from the threat, and writes the sub-ordinals. Use the state unassessed until the owner of the source gave a state, and name this owner. A passage of an incident report does not give a state.
