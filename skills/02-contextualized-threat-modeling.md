<!-- version 1.1 -->
# METEORSTORM Function 02: Contextualized Threat Modeling

## Task: the AN-THR process (six steps, fixed order; ETEN-A, WB key)

1. **Enumerate the LAYER.** AN, fixed. No parent; the entry anchors through its target.
2. **Confirm the source.** Threat-intelligence report, government attribution, peer-shared profile, OSINT, or internal hunt. "The source defines the TOE." Declare SOURCE observable or synthetic.
3. **Set the TAG to THR.**
4. **Assign the ORDINAL.**
   - Two digits from 00, one per distinct threat.
   - Ordinals come from the Security Operations Center's running threat register; "an ordinal is issued once and never renumbered".
5. **Enumerate the TOE.**
   - "One enumerated platform element (PCE, SEG, SVC, or AST) the source states the threat is directed against. Concrete, not broad, at the lowest layer the source resolves. One element, not a list: the blast radius is real but it is description, not target."
   - It becomes the shared anchor: the attack path, signature and measure name it too.
   - An asset beats the service above it whenever the source names the thing itself.
6. **Write the DESCRIPTION.** Threat actor or class, assessed capability, and the source citation: "the line a peer operator will read to act on the element."

**Then repeat** until the three departments' priority threat list is covered.

### Exclusions, coverage, scope

- A candidate with no enumerable target is excluded on the record with its gate reason. It "waits until the CONOPS adds the element or the threat is scoped out". No exclusion format is published (NR-14).
- Coverage: "At least one threat per segment in scope, and you can name where coverage is thin."
- "Ruling: the TOE decides scope, not the attack medium, so jamming is enumerated."
- An entry that resolves to two elements is two threats: "an entry that resolves to two elements cannot be detected or hardened as one thing".

## What the program does
Send one threat in the form. The program assigns the ORDINAL. Without a source citation the program refuses the threat. Record each excluded candidate with its gate reason in the form. A second threat with an enumerable target is not an exclusion: write it in `other_threats`. The program finds the segment that the TOE covers. Name each other segment in `thin_coverage`. The DESCRIPTION also has a confidence level with its reason (NR-13). If a text names a source, for example S2, give a passage of it.
