# Guide 1: Maltego

At the end you can move around the screen, add and link entities, run an action, change the layout, save and export.

## 1. Words

| Word | Meaning |
| --- | --- |
| Entity | One icon on the graph. It is one thing, for example a ground station |
| Link | An arrow between two entities |
| Graph | The white area with entities and links. You save it as one file |
| Action | Maltego calls it a **transform**. It takes the entity that you select and gives a result |
| Machine | A set of actions that run one after the other with one click |

## 2. Start

1. On the desktop, double-click the icon **Maltego for Space**. The desktop can show a shorter name.

   ![The desktop icon](img/1-icon.png)

   You see the Maltego window with the tab **Home**. Always start with this icon. If you start Maltego in a different way, the
   space actions do not run.

## 3. Open the example

1. At the top left, click the small folder icon **Open**. You see the window **Open graph**.
2. In this window, click the icon at the far right, next to **Look In**. The files now show as a list.
3. Click one folder in the list. Then press the key **M** until **Maltego for Space** is selected. Double-click it.

   ![The window Open graph](img/1-open.png)

4. Double-click **satcom provider network (aa22-076)**. You see a graph with 22 entities.
5. Press **Ctrl+Q**. The full graph fits in the window.

If you see a warning that Maltego is already running, click **Cancel**. Then open the file again.

## 4. The screen

![The Maltego window with numbers](img/1-screen.png)

| Number | Name | Use |
| --- | --- | --- |
| 1 | Entity Palette | All types of entity. You drag them to the graph |
| 2 | Graph | Your work |
| 3 | Output | The text result of each action. Read it after each action |
| 4 | Overview | A small map of the graph |
| 5 | Property View | The fields of the entity that you select |
| 6 | Run View | The actions and machines for your selection |
| 7 | Tabs and buttons | The menus. **Investigate** is the most important |

Try these:

1. Turn the mouse wheel on the graph. The graph gets larger or smaller.
2. Press **Ctrl+Q**. The full graph fits in the window again.
3. Click one time on **Network Management Plane**. It gets a circle. Its fields show in the Property View (5).
4. Click on an empty part of the graph. The circle goes away.
5. Press **Ctrl+A**. All entities are selected. At the bottom right you see "22 of 22 entities".

## 5. Make a graph

1. In **Investigate**, click **New**. You see an empty graph with the name **New Graph (1)**.
2. In the **Entity Palette**, click in **Search** and type `pce-te`. You see **Terrestrial Environment (PCE-TE)**.
   The code in brackets is the best word to search, because it gives only one type.

   ![The palette after a search by word](img/1-palette.png)

3. Hold the left mouse button on this name, move it to the graph and let go. You see one blue icon.
4. In **Search**, delete the text and type `seg-gr`. Drag **Ground (SEG-GR)** to the graph, to the right of the first icon.
5. Click on an empty part of the graph.

If a type shows two times, one is in the group **Recently Used**. The two are the same.

## 6. Add a link

1. Hold the left mouse button on **Terrestrial**, move to **Ground**, and let go. You see the window **Properties**.

   ![The link window](img/1-link-window.png)

2. In **Label**, type `contains`. Click **OK**. You see an arrow with this word.

To move an icon, first select it with one click. A drag from an icon that is not selected makes a link.

## 7. Run an action

1. Right-click **Ground**. You see the window **Run Transforms** with a search field.
2. If the search field has old text, click the small bin icon in it. The window keeps the text of the last search.
3. Type `check this element`. Click **Check This Element**.

   ![The result has a red dot](img/1-check-red.png)

   You see a red dot on **Ground**. The Output window gives the reason: "It has no parent."

The arrow is only a drawing. The field **Parent** makes the relation. You repair it now.

## 8. Change the fields

1. Double-click **Ground**. You see the window **Details**.
2. Click the tab **Properties**. The field **Check text** shows the fault.

   ![The fields](img/1-properties.png)

3. In **Description**, type `The ground station of the provider`.
4. In **Parent (PCE)**, type `PCE:TE:Terrestrial:00`. Click **OK**.
5. Double-click **Terrestrial**, click **Properties**, and type `The land where the provider works` in **Description**. Click **OK**.
6. Click on an empty part of the graph. Press **Ctrl+A**.
7. Right-click **Ground**. In the search field, click the small bin icon to delete the old text, type `check this graph`, and click it.

   ![Green and yellow](img/1-check-good.png)

   The red dot is gone. Green is good. Yellow is advice: no other element uses **Ground** yet. This is correct, because the graph
   is not complete.

## 9. Save

1. At the top left, click the disk icon **Save**. You see the window **Save Graph**.
2. In **Files of Type**, choose **Maltego Graph (old format) (*.mtgx)**. The product can read only this format.

   ![The file type](img/1-save-type.png)

3. Go to the folder **Maltego for Space**, as in part 3. In **File Name**, type `my first graph`. Click **Save**.
   At the bottom left you see "my first graph saved."

The coloured dots are not in the file. Run the check again after you open a file.

## 10. Change the layout

1. Click the tab **satcom provider network (aa22-076)**.
2. At the left of the graph, below **Layout**, click the buttons one by one. Maltego moves the entities each time. If the graph is
   small, it shows circles in place of icons.
3. **Undo does not bring the first layout back.** Close the tab with its **x**, click **Don't Save**, and open the file again as in part 3.

Guide 3 shows an action that makes the clear layout from left to right again.

## 11. Export a picture

1. Click the tab **Import | Export**, then **Export Graph as Image**. You see the window **Save**.

   ![The export window](img/1-export.png)

2. Type a name in **File Name**.
3. In **Image zoom level (%)**, type `100`. A small number, as in the picture above, gives a picture that you cannot read.
4. Select **Whole graph**. Click **Save**. You see "Image generated successfully." Click **OK**.

## Check yourself

- Which window gives the reason when an action finds a fault?
- What makes the relation: the arrow or the field **Parent**?
- Why do you press Ctrl+A before **Check This Graph**?

Next: [Guide 2: METEORSTORM](2-meteorstorm.md)
