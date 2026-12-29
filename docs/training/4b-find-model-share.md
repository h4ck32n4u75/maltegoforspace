# Guide 4b: Find, model and share an incident

At the end you can find an incident, make its METEORSTORM chain from public reports, send it to MISP as a draft, and see who can read it.

| Part | You need |
| --- | --- |
| 1 to 6: find and model | A language model that can call functions. See guide 3, part 7 |
| 7 to 10: share | MISP, connected as in [guide 4a](4a-misp-setup.md) |

**Without a language model:** read parts 1 to 6, and do parts 7 to 10 with the graph **satcom provider network (aa22-076)**.

**The example.** Kestrel Orbital is a hypothetical company. Its devices, addresses, satellite and reports are simulated. A satellite operator sends a command and gets no confirmation. Was it the satellite, the radio link, or an attack on the ground?

**What it costs.** One clean run of the five functions and the two agents used about 240000 tokens in our test. With all corrections, this example used about 1.2 million. Your model service takes money for tokens, so set a spending limit at your provider first.

The pictures show a recorded run. Your answers and your token numbers will be different.

## Optional: look at the facts first

Open **kestrel orbital (training)** from the folder **Maltego for Space** in your home folder.

1. Right-click the domain **kestrel-orbital.example**. Choose **Maltego for Space**, **Space 7: Training**, **Look Up Training Target (simulated)**. Do the same on the VPN name, and then on its address. Two ports are open. This shows that the device can be reached. It does not show that somebody attacked it.
2. Right-click **KESTREL-1**. Choose **Space 6: Satellite**, **Check Past Passes**. The satellite was 49 degrees above the horizon at the time of the report about a van with an antenna.
3. Select **UNKNOWN OBJECT** and **KESTREL-1**. Right-click one of them and run **Compare Two Satellites (RPO)**. The object stays near the satellite.

The installer also put a simulated packet capture in the same folder: **kestrel orbital, telecommands.pcap**. To read it, you need Wireshark, a free program that comes with Kali.

1. Open the file in Wireshark. Right-click the first packet and choose **Decode As**. In the column **Current**, choose **CCSDS**. Click **OK**.

   ![Decode As CCSDS](img/4b-capture.png)

2. In the menu **View**, **Time Display Format**, choose **UTC Time of Day**.
3. In the filter field, type `ccsds.type == 1` and press Enter. You see three telecommands. The first one is at 14:08.
4. Change the filter to `ccsds.type == 0`. These packets are the telemetry. The text at the bottom right does not change: 25 commands accepted, 0 rejected, no carrier lock.

The commands left mission control, and the satellite did not lock on to the signal of the station. The capture does not tell you why. For that, you need the reports and the five functions.

## 1. Find an incident

1. Double-click the desktop icon **Maltego for Space**. In the window of Rubani, click **Find an incident**.
2. Type `Kestrel Orbital`. Click **Search**. The result is "No incident with these words".

   ![Find an incident](img/4b-find.png)

The window always looks in this order:

| Place | What leaves your computer |
| --- | --- |
| 1. This computer and your MISP | The words go only to your MISP |
| 2. The web | Only your words and dates go to the model service, and only after you click **Search the web** |
| 3. Public sources | Nothing. You open a page in your browser |
| 4. Your own link, PDF or text | Nothing |

If place 1 has a result, you can click **Open it** or **Use it as a source**.

3. In place 4, type the name `Kestrel Orbital ground station attack (hypothetical)` and click **Add the sources**.

## 2. Add and confirm the sources

1. In the folder **Maltego for Space**, open **kestrel orbital, report 1 platform.txt** in a text editor. Select all of the text and copy it.
2. In Rubani, click the box **Or paste the text of a report**, paste the text, and click **Add** below the box. This is source S1.
3. Do the same with **kestrel orbital, report 2 incident.txt**. This is source S2.

   ![The sources](img/4b-sources.png)

4. Is each source the correct report? Then click **Confirm these sources**.

For a public incident, paste the addresses in **Links to public reports, one on each line**. If a page refuses programs, the window names it. Save that page as a PDF in your browser, and click **Add a PDF**.

The model uses only these sources. The best source is the operator, then a government, a security laboratory, and the press. Use two independent sources if they exist.

## 3. Function 01: first the scope, then the root

1. Click **Propose the scope**. Rubani asks if you want to share. Click **See the data**, read it, and click **Share this graph**.
2. Read the scope: the resilience objective, the requirements, what is in scope, and what is out of scope with the reason.

   ![The scope](img/4b-scope.png)

3. If it is correct, click **Confirm the scope**. If not, click **Do the scope again**. No element exists before you confirm.
4. Click **Propose Function 01, Concept of Operations**. Read the proposal. Each element shows the words of the source that support it, or says that no source states it.

   ![A proposal with the words of the source](img/4b-proposal.png)

5. Click **Accept**. A new tab opens with the root: environment, segments, services and assets. Click one entity. In **Run View**, start **Connect Rubani** in this new tab.
6. Open **Success conditions of Function 01**. Each condition has "Pass", "Not met" or "Not known", and the rule that it comes from.

   ![The success conditions](img/4b-conditions.png)

7. Click **Confirm the root** if the root is complete and correct.

Your elements can be different from the pictures. A model does not give the same answer each time. That is why you read it.

## 4. Functions 02 to 05

For each function: click **Propose**, read the card, and click **Accept** or **No**. Do them in this order. The program does not permit a different order.

| Function | What comes on the graph | What you check |
| --- | --- | --- |
| 02 Contextualized Threat Modeling | The threat (AN-THR) | Does it have one target, and does a source state it? |
| 03 Converged Detection Engineering | The attack path (AN-ATT), with its required data sources (RDS) and required signal sources (RSS) | Can someone observe each step of the path? |
| 04 Incident Response Preparation | The detection signature (AN-DET), with a RootA rule and a playbook | Does the playbook have the stages assess, contain, recover and report? |
| 05 Adversary Management | The resilience measure (AN-RES) | Does it protect the same element that the threat is directed against? |

- **Required data source (RDS):** something that is received as a record, for example a login record.
- **Required signal source (RSS):** something that is measured in the physical layer, for example the received power or the lock status.

In the proposal of Function 04, click **Detection rule, full text** and **Playbook, all steps**. Read both before you accept.

![The playbook in the proposal](img/4b-playbook.png)

A rule has the text NOT TESTED if there is no test server for rules on your computer. A rule that was tested on synthetic logs is also not validated on real logs.

At the end, click **Confirm the chain**. Click **Clear layout in a new tab** to read it from left to right.

![The full chain](img/4b-chain.png)

This picture shows the chain of the example with larger names. In Maltego, the names are smaller. Zoom in to read them.

## 5. Independent check

1. Click **Ask the Chain Reviewer**. This agent looks for statements that the sources do not support.

   ![The answer of the Chain Reviewer](img/4b-reviewer.png)

2. Read each finding: BLOCK, FIX or NOTE. To correct a function, click **Do Function ... again**. This also removes the later functions.
3. Click **Ask the Lead Analyst**. This agent checks each of the 35 published steps. It signs the chain only if all steps comply. Else it returns the chain with the corrections.

A change of the chain cancels the signature. A signature is the opinion of a language model. It does not replace a person. Our chain of this incident needed several rounds before the Lead Analyst accepted 35 of 35 steps, so do not expect a signature at the first try.

## 6. Check This Chain

1. Press **Ctrl+A**. Right-click one element and run **Check This Chain**.
2. Read the Output window. Correct each fault before you share.

## 7. Send a draft to MISP

Use a test server for this exercise.

1. Press **Ctrl+A**. Right-click one element and run **Send Draft to MISP**. A window opens. Do not click **OK** yet.

   ![Send](img/4-send.png)

2. Read the lines at the top of the window:

   | Line | What it tells you |
   | --- | --- |
   | WHAT | What is sent: the elements, rules, playbooks, sources, and the record of the work |
   | READ IT | A file on your computer with the full text of the draft. Open it and read it |
   | WHERE | The address of the MISP |
   | WHO | Who can see it after you send it |
   | CHECKED | If the chain has faults, and if the Lead Analyst signed it |
   | NEXT | What you do now |

3. Choose the **TLP mark**. For public information, choose **TLP:CLEAR**. If you are not sure, ask.

   | Mark | Who may read it |
   | --- | --- |
   | TLP:RED | Only the persons that you name |
   | TLP:AMBER+STRICT | Only your organisation |
   | TLP:AMBER | Your organisation, and its clients who need to know |
   | TLP:GREEN | Your community, not the public |
   | TLP:CLEAR | Everyone |

4. Clear the box of each element that you do not want to send. If you see **Relation to a record in MISP**, choose the record of the same incident, or **None**.
5. Click **OK** to send, or **Close** to stop. After **Close** you see "Nothing was sent."
6. You see the number of the event, and the line **STATE DRAFT**.

**A draft is not shared.** Only your organisation and the administrators of this MISP can see it. This product cannot publish, change or delete an event.

## 8. Compare with MISP

1. Press **Ctrl+A**. Right-click one element and run **Compare with MISP**.
2. You must see "0 different, 0 only here, 0 only in MISP". The program reads the event from MISP and compares each element, its rule, playbook, sources and links.

## 9. A person shares it

You do this in the web page of MISP, not in Maltego.

1. Open the event. Look at the tags, the objects, their relations, the rule, the playbook and the sources. Is all of it correct?
2. Think about the two different things:

   | | TLP mark | Distribution |
   | --- | --- | --- |
   | What it is | A rule for people | A setting of MISP |
   | What it does | Nothing by itself. A person must obey it | Decides who can see the event |

   They must agree. For example, TLP:AMBER with **This community only** is wrong: each organisation on this MISP gets the event.
3. Click **Edit Event** and set the **Distribution**.

   | Distribution | Who can see the event |
   | --- | --- |
   | Your organisation only | Only your organisation |
   | This community only | Each organisation on this MISP |
   | Connected communities | Also the organisations on the MISP servers that are connected directly |
   | All communities | Also the servers behind them |
   | Sharing group | The members of the group |

   **Attention.** From this moment the other organisations can see the event, **also before you publish it**.
4. Click **Publish Event** and confirm. MISP now sends the event to connected servers, if the distribution permits it.
5. In Maltego, run **Compare with MISP** again. The line **STATE** now shows **SHARED**, and the line **WHO** names who can see it. If the mark and the distribution do not agree, you see **WARNING**.

| STATE | Meaning |
| --- | --- |
| DRAFT | Only your organisation can see it |
| OPEN DRAFT | Not published, but the distribution lets others see it |
| SHARED | Published, and others can see it |
| PUBLISHED, NOT SHARED | Published, but only your organisation can see it |

You cannot take back what others have read. Stop before step 3 if you are not sure.

## 10. The other organisation opens it

A person in a different organisation on the same MISP, with this product:

1. Runs **Search MISP** and types `Kestrel Orbital`.
2. Right-clicks the event and runs **Open Incident Chain**. A new tab opens with the same chain. The rule, the playbook and the sources are in it.
3. Runs **Compare with MISP** and sees 0 differences.

To see the single values of an event in the same graph, run **Open Event**. To find which events have one element, run **Find This in MISP**.

After the exercise on a test server, give the event number to the person who manages it, so that they can delete the event.

## If your MISP has the SCOR library

The SCOR library has incidents that are complete. A public MISP does not have it.

1. Click an entity. In the **Run View**, click the triangle next to **Build Chain from Incident**. In **Words**, type the name of an incident. Click **Ok**.
2. Click the box of the incident, and click **Next**. A new tab opens with the chain.
3. Copy a detection signature to a new graph. Run **Show Detection Rule**, **Show Playbook** and **Show Sources**.
4. Click the detection rule. In the **Property View**, find **Rule text** and click its small button **...** to read the full rule.

## Check yourself

- What leaves your computer when you search place 1, and what when you search the web?
- Who confirms the scope, the root and the chain?
- When can another organisation see your event: after you send it, after you set the distribution, or after you publish it?
- What is the difference between the TLP mark and the distribution?
