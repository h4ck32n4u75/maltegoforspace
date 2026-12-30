# Guide 3: Maltego for Space

At the end you can read and build a chain with the actions, use the machine **Check and Report**, and ask Rubani.

## 1. Start

1. Double-click the desktop icon **Maltego for Space**. Click the folder icon **Open**, go to the folder **Maltego for Space**, and
   open **satcom provider network (aa22-076)**. Press **Ctrl+Q**.
2. Right-click **Network Management Plane**. You see the window **Run Transforms**.

   ![The menu](img/3-menu.png)

3. Click **Maltego for Space** in this window to see the groups. The arrow at the top left of the window goes back. You can also type the name of an action in the search field.
   Delete old text first. Press **Esc** to close the window.

## 2. Build a chain from one element

Work in a new graph. When an action adds an entity, Maltego changes the layout of the graph. Then your first graph stays clear.

1. Click **Network Management Plane**. Press **Ctrl+C**.
2. Click **New**. Click on the empty graph. Press **Ctrl+V**. You see one element.
3. Right-click it and run **Show Parents**. You see **Provider Teleport**, one layer up.

   ![Show Parents](img/3-parents.png)

4. Right-click **Network Management Plane** and run **Show Children**. You see **Administrative Accounts** and **Remote Access Tooling**.
5. Run **Show Analytics on This Element**. You see the threat **Brute force logins** with a red dashed arrow.

   ![Parents, children and a threat](img/3-analytics.png)

6. Copy **Brute force logins** to one more new graph, as in steps 1 and 2. Run **Show Targets**. You see the element that the threat is directed against.

   ![Show Targets](img/3-targets.png)

All actions for a chain:

| Action | Result |
| --- | --- |
| Show Parents | One layer up |
| Show Children | One layer down |
| Show Targets | What a threat, attack path, detection or resilience measure concerns |
| Show Analytics on This Element | The threats, attack paths, detections and resilience measures on this element |
| Show Full Chain | All elements and links, in the same graph |
| Open Chain in New Graph | All elements in a new tab, with the clear layout from left to right |

Your Maltego plan can limit an action to 24 results. **Open Chain in New Graph** has no such limit. In the same graph, click **Select All** and run **Show Full Chain** again
to see the other elements.

## 3. Get the clear layout

1. Right-click **Network Management Plane** and run **Open Chain in New Graph**. A new tab opens with the 22 elements. The Output window
   shows the name of the new file in the folder **Maltego for Space**.

## 4. Check a graph with one click

1. In the tab with the full chain, press **Ctrl+A**.
2. In the **Run View**, at the left, find **Check and Report** below **Machines**. Click the small triangle next to it.
3. If you see "Results Limited", click **OK**. This is a note about your Maltego plan.

   ![Check and Report](img/3-check.png)

   You see "Checked 22 elements: 0 fault(s), 4 advice". **Space Segment** has a yellow dot: no other element uses it. The other
   advice says what a full chain also has.

## 5. Rule, playbook and sources

1. Right-click **Network Management Plane** and run **Show Detection Rule**. The Output window shows "no detection signature covers it".
2. Run **Show Playbook** and **Show Sources**. They also give the reason in the Output window.

This example has no rule. In guide 4b you make a chain that has a rule, a playbook and sources.

## 6. Satellite passes

1. Click **New**. In the **Entity Palette**, search `satellite` and drag **Satellite** to the graph. You see the International Space Station.
2. Right-click it and run **Lookup Satellite Passes**. The Output window shows "Fill in the field Observer latitude of the satellite first".

To get real passes you need a free key from n2yo.com. Type `~/.local/bin/mfs key set n2yo` in a terminal. A small window opens. Paste the key there and
click **Check and Save**. The action sends the satellite number and the position of the observer to n2yo.com.

3. Double-click the satellite and click the tab **Properties**. In **Observer latitude**, type `51.4779`. In **Observer altitude (m)**, type `46`.
   Leave **Observer longitude** at `0.0`. This is the public position of Greenwich. Click **OK**.
4. Run **Lookup Satellite Passes** again. You see a new entity with the number of passes. Your number is different from the picture.

   ![Six passes of the space station](img/3-passes.png)

5. Double-click the new entity and click **Properties**. **All passes** has the start, the end, the direction and the highest angle, in UTC.

## 7. Ask Rubani

Rubani is the copilot of this product. It is a window beside Maltego. It reads your graph and answers questions about it.

1. Open **satcom provider network (aa22-076)** and click one entity.
2. In the **Run View**, at the left, find **Connect Rubani** below **Machines**. Click the arrow at its right. In a small window you see
   only **Con...**. If you see "Results Limited", click **OK**.

   ![Rubani beside Maltego](img/3-rubani.png)

   The window of Rubani shows the name of the graph and "22 entities". From now on it follows the graph.
   Some Maltego plans give at most 24 entities. Rubani then says that a larger graph is not complete.
3. Click **Choose a language model**, or **Model** at the top right. A model on this computer needs no key, and no data leaves the computer. For a service on the
   internet you need a key. Type a key only in the key window, never in Maltego and never as a question.
4. Click **Network Management Plane** on the graph. In Rubani, type `What is this?` and click **Send**.
5. The first question of each graph asks **Share this graph?** Click **See the data** and read it. Then click **Share this graph**, or **No**.

   ![The answer](img/3-rubani-answer.png)

6. Read the answer and compare it with the graph. An answer is a proposal, not a fact. Your answer has different words from the picture.

The line near the top shows which model you use and if data leaves the computer. **Stop sharing** ends it. Data with the mark TLP:RED never goes
to a service outside this computer. TLP:AMBER needs a second approval. Data without a mark has no such stop: you must decide.

## 8. New elements

1. Click the threat **Brute force logins** on the graph. In Rubani, click **Add a detection**.
2. Read the card **Proposal**. It shows the full name (ETEN), the description and the target. Click **Why** to see the reason.
3. Clear the box of an element that you do not want. Click **Accept**. The element comes on the graph.

   ![Accept](img/3-rubani-accept.png)

   In a small window Maltego can show circles in place of icons. Turn the mouse wheel to go nearer, or click **Clear layout in a new tab**.
4. Press **Ctrl+A** and run **Check This Graph**.

To keep an answer, click **Put this answer on the graph** below it. To read it again later, right-click the answer entity and run
**Read Answer**. The text shows in the window of Rubani.

Rubani cannot change your graph without your click on **Accept**. It cannot send data to MISP, publish or delete.

## 9. What Rubani does with an incident

Click **Find an incident** in Rubani to see the four places where it looks: this computer and your MISP, the web, public sources, and your own report. Click **Close**. Nothing is sent before you click a
search button.

Rubani can then lead you through the five functions of METEORSTORM. In Function 03 you see two short names:

- **Required data source (RDS):** something that is received as a record, for example a login record.
- **Required signal source (RSS):** something that is measured in the physical layer, for example the received power or the lock status.

At the end, two other agents can check the chain: the **Chain Reviewer** compares it with the sources, and the **Lead Analyst** checks each published step. Guide 4b does all of this.

## Check yourself

- Which action gives the clear layout back?
- Where do you read which data leaves your computer?
- Who decides if a proposed element comes into the graph?

Next: [Guide 4a: Connect MISP](4a-misp-setup.md). Without MISP: [Guide 4b: Find, model and share](4b-find-model-share.md)
