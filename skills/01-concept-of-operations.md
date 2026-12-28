<!-- version 1.1 -->
# METEORSTORM Function 01: Concept of Operations

### The layer gates

| Layer | Definition | Gate |
|---|---|---|
| PCE | "Operational zone in which a capability primarily exists or is exercised." | A WHERE, a zone, not a thing in it |
| SEG | "Service and asset enclaves that compose the system across environments." | An ENCLAVE of services and assets, not the zone and not the hardware inside |
| SVC | "Functional planes that organize control and data responsibilities." | A functional RESPONSIBILITY, not what it is built from |
| AST | "Asset classes composing the system and its interfaces." | A CONCRETE ELEMENT |

**Tiebreak:** PCE and SEG share tag names (Orbital vs Space, Aquatic, Deep Space). Zone means PCE; a group of services and assets means SEG.

## Task: the normative ETEN Process (eight steps, fixed order, per element)

The frame "repeats for each layer; only the input, the parent rule, and the scope change." The text below is from the workbook and the ETEN reference.

1. **Set the SCOPE.** "From the resilience objective and the requirements that drive the decomposition ... An element outside the scope is not enumerated."
2. **Select the LAYER.** Top down: PCE, then SEG, then SVC, then AST. Confirm the element passes the layer gate. "An element that fails the gate is reclassified, not forced through."
3. **Select the TAG.** From the taxonomy for that layer. "Never invent one."
4. **Write the LABEL.** "Exactly as the taxonomy publishes it."
5. **Assign the ORDINAL.** Two digits from 00, counted per TAG within the layer. "Issued once and never renumbered, with gaps retained as canon." Ordinals "survive re-parenting".
6. **Link the PARENT.**
   - PCE is the root and takes no parent.
   - "A SEG element names one or more PCE elements in PARENT. A SVC element names one or more SEG elements in PARENT. An AST element names every SVC element it carries in PARENT, at least one."
   - Census counts records, not parent links (see NR-05).
7. **Set the OPTIONAL FIELDS.**
   - SVC sets "DISTRIBUTED: Y when PARENT lists two or more segments, N when the service runs on a single segment."
   - AST may set SUBSYSTEM: "a short free-text group name reused verbatim on every asset in one coherent group".
   - TARGET and SOURCE belong to analytic elements only.
8. **Write the DESCRIPTION.** "One plain sentence for this exact instance, written at its own layer." The Step 02 gate applies again here:
   - PCE: the zone, its location, role and jurisdiction.
   - SEG: the enclave, never its hardware.
   - SVC: begins "The service that ...".
   - AST: begins with its element class: "The physical ...", "The embedded ...", "The flight software ...", "The stored ...", "The transmitted ...". Include make, model or version where applicable.

**Loop:** "Repeat for the next instance. When no more remain, the layer is fully enumerated."

### Validation before done

- Every SEG names an enumerated PCE.
- Every SVC names at least one SEG, with DISTRIBUTED honest.
- Every AST names at least one SVC, and every service it carries.
- Every upward walk reaches a PCE. Reconvergence is legal; cycles are not.
- All five fields are present on every element.
- "One identifier carries exactly one description, everywhere it appears."
- Counts are derived from the inventory and compared.

## What the program does
The work has two results. First only step 1: send the scope, with what is out of scope and why. The user confirms it, and before that no element is enumerated. Then send steps 2 to 8 in one form: for each element decide what it is (`kind`) before its layer. Assign each ORDINAL from 00 in its TAG, and give the counts of your form. The program compares the counts and sets DISTRIBUTED from the number of parents. If the sources do not state a part of a description, for example the jurisdiction, say so in it.
