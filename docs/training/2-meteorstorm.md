# Guide 2: METEORSTORM

At the end you can name an element, put it in a layer, and attach a threat to its target.

## 1. Five layers

The taxonomy describes itself in these words:

> Multiple Environment Threat Evaluation of Resources Space Threats and Operational Risk to Missions (meteorstorm) taxonomy for modeling space, cyber, and multi-domain threats and resilience across five layers: Primary Capability Environment (PCE), Segment (SEG), Service (SVC), Asset (AST), and Analytic (AN).

The Primary Capability Environment Layer has five environments: Terrestrial, Aquatic, Aerial, Orbital, and Deep Space.

| Code | Layer | Definition in the taxonomy | In the example |
| --- | --- | --- | --- |
| PCE | Primary Capability Environment Layer | Operational zone in which a capability primarily exists or is exercised. | Provider Ground Estate |
| SEG | Segment Layer | Service and asset enclaves that compose the system across environments. | Provider Teleport |
| SVC | Service Layer | Functional planes that organize control and data responsibilities. | Network Management Plane |
| AST | Asset Layer | Asset classes composing the system and its interfaces. | Administrative Accounts |
| AN | Analytic Layer | Analytic constructs for threat, detection, and resilience. | Backup account misuse |

The first four layers describe the **platform**. A PCE is the root and has no parent. Each other element of these layers has one or more **parents** one layer up.
The fifth layer is the **Analytic Layer**. Its elements have no parent. They have a **target** on the platform.

One root is one chain. Do not make a link between two chains.

The five functions of METEORSTORM make a chain, in this order. Guide 4b does them for a real incident.

| Function | Result |
| --- | --- |
| 01 Concept of Operations | The platform: PCE, SEG, SVC, AST |
| 02 Contextualized Threat Modeling | The threat (AN-THR) |
| 03 Converged Detection Engineering | The attack path (AN-ATT), and what you need to see it: required data sources (RDS) and required signal sources (RSS) |
| 04 Incident Response Preparation | The detection signature (AN-DET), with its rule and playbook |
| 05 Adversary Management | The resilience measure (AN-RES) |

- **Required data source (RDS):** something that is received as a record, for example a login record.
- **Required signal source (RSS):** something that is measured in the physical layer, for example the noise floor, the received power or the lock status.

An attack path can need the two, one of them, or none. "None" is also an answer: nobody can detect that path as it is written.

## 2. The full name

Each element has a full name (ETEN) with four parts: `SVC:CP:Control Plane:00`

| Part | Here | Meaning |
| --- | --- | --- |
| Layer | SVC | Service Layer |
| Tag | CP | The type in this layer |
| Label | Control Plane | The name of the type. Do not change it |
| Ordinal | 00 | The number. The second Control Plane in the chain is 01 |

The **short name** is your own name for the element. It shows below the icon. The full name stays in the fields.

## 3. Read the example

1. Double-click the desktop icon **Maltego for Space**. Click the folder icon **Open**, go to the folder **Maltego for Space**, and
   open **satcom provider network (aa22-076)**. Press **Ctrl+Q**.
2. Read from left to right: environment, segment, service, asset, and then the threats in red.
3. Click **Network Management Plane**. In the Property View, find **Full name (ETEN)** and **Parent (SEG)**.
4. Click **Brute force logins**. This is a threat. It has **Targets** in place of a parent.

## 4. Build a chain

You make a chain with one element in each layer.

1. Open **my first graph** from guide 1. If you do not have it, do parts 5 to 9 of [guide 1](1-maltego.md).
2. In the **Entity Palette**, search `svc-cp`. Drag **Control Plane (SVC-CP)** to the graph.
3. Search `ast-da`. Drag **Data Asset (AST-DA)** to the graph.
4. Search `an-thr`. Drag **Threat (AN-THR)** to the graph.

   ![Five elements, three without a link](img/2-five-elements.png)

5. Double-click each element, click the tab **Properties**, fill in these fields, and click **OK**. Leave the other fields as they are.

| Element | Short name | Description | Parent or Targets |
| --- | --- | --- | --- |
| Control Plane | `Network Management Plane` | `The service that manages the customer networks` | Parent: `SEG:GR:Ground:00` |
| Data | `Administrative Accounts` | `The accounts with full rights` | Parent: `SVC:CP:Control Plane:00` |
| Threat | `Backup account misuse` | `A person uses the backup account to log in` | Targets: `AST:DA:Data:00` |
| Terrestrial | `Provider Ground Estate` | No change | None |
| Ground | `Provider Teleport` | No change | No change |

   ![The fields of the threat](img/2-threat.png)

The field **Target type** shows `TOE`. Do not change it:

| Code | Meaning | Used by |
| --- | --- | --- |
| TOE | Target of Exploitation | Threat, attack path, indicators |
| TDM | Target of Detection Method | Detection signature |
| TRE | Target of Resilience Enhancement | Resilience measure |

## 5. Draw the links from the fields

You do not draw the other arrows. The fields have the relations.

1. Click on an empty part of the graph. Press **Ctrl+A**.
2. Right-click one element. In the search field, click the small bin icon to delete the old text, type `show full chain`, and click it. You see the arrows. The arrow of the threat is red and dashed.

## 6. Check the chain

1. Press **Ctrl+A**. Right-click one element. In the search field, click the small bin icon to delete the old text, type `check this graph`, and click it.

   ![Five green dots](img/2-final.png)

   You see five green dots. The Output window shows "0 fault(s), 3 advice". The advice is correct: a full chain also has an attack path, a
   detection signature and a resilience measure.
2. Press **Ctrl+S** to save.

## 7. If you see a red dot

| Text | What to do |
| --- | --- |
| It has no parent | Fill in the field **Parent** with the full name of an element one layer up |
| The parent is not in the chain | Select all elements (Ctrl+A) and run the check again. If the fault stays, compare the two full names |
| The parent is in the wrong layer | Choose a parent one layer up: AST to SVC, SVC to SEG, SEG to PCE |
| This full name is in the chain two times | Change the ordinal of one of them, for example `01`. Change it in the full name also |

## Check yourself

- Which layer has **Administrative Accounts**?
- What does a threat have in place of a parent?
- What is the full name of a second Data Asset in this chain? (`AST:DA:Data:01`)

Next: [Guide 3: Maltego for Space](3-maltego-for-space.md)
