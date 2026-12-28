<!-- version 1.1 -->
# METEORSTORM Function 04: Incident Response Preparation

## Task A: the AN-DET entry (ETEN-A seven steps; the workbook folds step 07 into its "second deliverable")

1. **LAYER** AN.
2. **Verify the format.**
   - A complete RootA rule: the mandatory `name` and `detection` (language plus body), the optional fields the source supports, and the METEORSTORM block appended last.
   - "A bare vendor query (Splunk SPL, KQL, Sigma) with no RootA wrapper is not accepted."
   - No `status`, `falsepositives` or `title` fields: they are not in the RootA spec. Known benign causes go in `details`.
   - SOURCE is observable or synthetic.
3. **TAG** DET.
4. **ORDINAL** "taken from the path the signature covers".
5. **TDM.** "One enumerated platform element the signature observes, the same element the related AN-THR targets. TDM, not TOE." "The TDM is not chosen. It is inherited." Any structural layer is allowed.
6. **DESCRIPTION.** The complete rule, with the covered AN entries in `references` and the source citation.
7. **PLAYBOOK.**
   - `meteorstorm.playbook: PB-NN` on the rule, inside the METEORSTORM block.
   - The file sits beside the rule: same directory, same stem, `.playbook.yml`.
   - "A signature with no playbook is not shippable, and neither is a playbook with no signature."

**The METEORSTORM block:**

- `pce`, `seg`, `svc` and `ast` carry the target's parent chain from the CONOPS, down to the layer it resolves.
- `playbook`.
- `an.eten`.
- Exactly one of `an.toe`, `an.tdm`, `an.tre` (TDM for a signature), holding one element.

**How the Function 03 state is authored:**

| State | What to do |
|---|---|
| Available | "Author now, against the named source identifier. Put that identifier in logsource." |
| Partial | Author what fidelity supports, and "record in details exactly what the rule cannot see. Do not round Partial up to Available." |
| Gap | "Enumerate the AN-DET anyway, name the collection that would close the gap, give it an owner, and write the playbook." The playbook is marked `status: gap-blocked`; it is held to every check, and the status waives nothing. |

## Task B: the playbook

**Trigger:** "names the signature, the element it watches, the confidence at which the playbook runs, and why that threshold and not a higher one."

**Four stages, each populated:**

| Stage | Question it answers |
|---|---|
| assess | "Is this real, and is it aimed at us?" (the stage teams skip) |
| contain | "What stops it getting worse?" |
| recover | "What restores a known-good state?" |
| report | "Who is told, on what clock?" (not optional) |

**Roles:**

| Role | Holds | Never |
|---|---|---|
| Mission Lead | Accountable on every action | Executes |
| Security Operations | Responsible for cyber responses: identity, access, network, host, credential, signature, log, pipeline | Changes mission operational state |
| Satellite Operations | Responsible for space responses: commanding, vehicle state, link configuration, band selection, pass scheduling, safe mode, redundancy switching | Changes information-system state only |

Payload Operations takes no part.

**Effect test:** "Ask what the action changes, not where it is taken and not what verb it uses." Information-system state is `cyber`; mission operational state is `space`. Where the domain departs from the element's expectation, write a one-line `why`.

**Reversibility ladder (the level is derived, never chosen):**

| Reversibility | Level | Rule |
|---|---|---|
| reversible | solo | The Responsible role acts alone; Mission Lead is Accountable and Informed |
| disruptive | collaborative | The other operating role co-signs first, as Consulted |
| irreversible | escalated | Mission Lead approves first, written down before. Examples: safe mode, a filed regulatory change, destroyed volatile evidence |

**RACI:**

- R: exactly one, never Mission Lead.
- A: exactly one, always Mission Lead.
- C: the co-signer on a collaborative action.
- I: informed after the action.
- "An action needing two executors is two actions."

**Action record fields:** `id` (ACT:00 onward, consecutive, in stage order), `stage`, `domain`, `action` (an imperative performable at 02:00), `element` (never `on`), `why` where needed, `reversibility`, `level`, `raci`.

**Clocks:** "an early warning within 24 hours of becoming aware of a significant incident, a fuller notification within 72 hours, a final report within one month. The 24-hour clock starts on awareness, not on resolution." Security Operations is Responsible for starting the clocks; Mission Lead is Accountable.

**The minimum (all nine):**

1. Every stage has an action.
2. Every record is complete, with `why` where needed.
3. One A, and it is Mission Lead.
4. One R, never Mission Lead.
5. R matches the domain.
6. Level matches the ladder.
7. Every collaborative action names its co-signer.
8. At least one action names the TDM.
9. A report action names a clock and who starts it.

"Never met by writing a vaguer action."

**The validator** (verify-playbooks.py) checks V01 to V12:

| Check | What it confirms |
|---|---|
| V01 | Binding |
| V02 | Anchor |
| V03 | Stages |
| V04 | ACT ids |
| V05 | Accountable |
| V06 | Responsible |
| V07 | Separation |
| V08 | Domain matches role |
| V09 | `why` on a domain departure (WARN only) |
| V10 | Element resolves, and the TDM is named |
| V11 | Level and co-signer |
| V12 | Clock keyword |

It does not check RootA fields or the METEORSTORM block (NR-22).

## What the program does
Send the parts of the rule and the playbook in one form. The language of the detection is Elastic ES|QL. The program writes the RootA rule, the METEORSTORM block, the action ids, the level and the RACI. The program takes the ORDINAL and the TDM from the chain. It writes the state of the required source and its owner into the details: unassessed is not Gap, so do not call it a gap. No file is written beside the rule: the rule and its playbook stay together in the chain.
