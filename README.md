# #maltegoforspace

METEORSTORM entities and transforms for Maltego, so a platform in any of the
five METEORSTORM environments (Terrestrial, Aquatic, Aerial, Orbital, and Deep
Space) can be enumerated, linked and reasoned about in the workbench analysts already know.

`#maltegoforspace` `#spacecollectivedefense`

## Why this exists

Open source intelligence work has a home, and it is Maltego. Two decades of
investigative practice have settled there: the entity model, the transform
pattern, the graph as the unit of thought, and the muscle memory of analysts
who reach for it without being told to. It is the best OSINT workbench in the
world and it did not get there by accident.

Space cyber does not have that. The discipline is young, the vocabulary is
still being written, and the tooling tends to arrive as bespoke scripts that
die with the engagement that produced them.

This repository is the bridge. It equips our **[Space Cybersecurity Operations
and Resilience Platform Professional (SCORP²)™][scorp]** community with the
workbench rather than beside it, so an analyst investigating a satellite
ground segment works the same way they already investigate anything else: drop
an entity, right-click, follow the graph. Nothing new to learn about the tool.
Only the domain is new.

Two pieces make that bridge.

**METEORSTORM**, *Multiple Environment Threat Evaluation of Resources Space
Threats and Operational Risk to Missions*, supplies the taxonomy and the
ontology: **the common language the community needs.** It is a published
taxonomy, and an
**[official MISP taxonomy][misp-meteorstorm]**, for modeling space,
cyber, and multi-domain threats and resilience across five layers: Primary
Capability Environment, Segment, Service, Asset, and Analytic. With it comes an ontology that says how those elements relate:
every element names its parent, and an analytic finding names what it
concerns. This repository turns those 30 taxonomic elements into real Maltego
entity types, so a platform decomposition is a graph with typed nodes and
enforced parent relationships instead of a diagram someone drew once.

**[N2YO](https://www.n2yo.com/)** supplies the live sky. The satellite pass
transform reaches the public n2yo.com API and returns real orbital pass
predictions for a satellite over an observer location. That is classical
OSINT, pointed upward: the same enrichment reflex an analyst applies to a
domain or an address, applied to a spacecraft that is genuinely overhead at a
genuinely predictable time.

That transform is one example of the space-specific enrichment this workbench
will support, not the end of it. **Tell us what capabilities you want to
see.** Open an issue with the source you work from and the question you need
it to answer, and it becomes a candidate transform.

Together they are the point. A platform enumerated in METEORSTORM terms sits
on the same canvas as a satellite whose passes you just looked up, and the
analyst moves between them without changing tools or mental models.

## What you get

**41 entity types.** The 30 elements of the METEORSTORM taxonomy, each with its own icon in the
colour of its layer, and 11 helper types that are not part of the taxonomy: Satellite, Satellite
Passes, Proximity Check, Close Approach, Space Weather, MISP Event, Detection Rule, Playbook, Source, Rubani Answer, and the answer type of an earlier version.

**Actions in the right-click menu:**

| Group | Actions |
| --- | --- |
| Navigate | Show Parents, Show Children, Show Targets, Show Analytics on This Element, Show Full Chain, Open Chain in New Graph |
| Check | Check This Element, Check This Graph |
| Functions | Open Incident, Next Function, Check This Chain |
| Response | Show Detection Rule, Show Playbook, Show Sources |
| MISP | Connect to MISP, Search MISP, Open Event, Open Incident Chain, Find This in MISP, Compare with MISP, Send Draft to MISP |
| Copilot | Ask Rubani, Read Answer, Share Graph with MCP Client, Accept Proposed Elements |
| Satellite | Lookup Satellite Passes (n2yo.com), Check Past Passes, Check Close Approaches and Compare Two Satellites (RPO) (celestrak.org), Show Space Weather (NOAA) |

**Compare Two Satellites (RPO)** answers one question: does one satellite stay near the other one, or does it only
cross it? Select two satellites and run it. It uses public element sets, for three days before and after now, or before and after the report time. The
result is Stays near, Crosses, Not clear or Not near, with the smallest distance, the relative speed and the hours
near. The distance is an estimate, and the result does not show intent. Docked satellites, formations and
neighbours in the geostationary orbit also stay near each other.

**Check Past Passes** answers a question about a report: was the satellite above this place at that time? Type the place
and the **Report time (UTC)** in the satellite. It shows the opportunity, and not that somebody transmitted.
**Check Close Approaches** lists the predictions of CelesTrak SOCRATES. **Show Space Weather** gives the highest Kp of the
24 hours before the report time, with the words of NOAA for that level.

**Look Up Training Target (simulated)** works only with the hypothetical company `kestrel-orbital.example`. It shows how an
exposed VPN device is found, and no request leaves your computer. The graph `kestrel orbital (training)` is the start.

The machine **Check and Report** checks the full graph with one click. A red dot is a fault, a
yellow dot is advice, a green dot is good. The machine **Build Chain from Incident** searches MISP and
opens the chain of the incident that you choose. If an action has no result, it gives the reason in the
Output window.

## Install

**Before you start: Maltego is installed, and you are signed in to it.** Get Maltego from its [official page](https://www.maltego.com/downloads/).
This product was tested with Maltego 4.15.0 on Kali Linux. Other versions were not tested.

You also need Python 3.11 or later. The copilot window uses some programs of the system. This line installs what is not there:

```bash
sudo apt install git python3-venv chromium xdotool xsel python3-gi gir1.2-gtk-3.0 gir1.2-wnck-3.0
```

Then install Maltego for Space:

```bash
git clone https://github.com/h4ck32n4u75/maltegoforspace.git
cd maltegoforspace
./install.sh
~/.local/bin/mfs doctor
```

The first test shows "note" at the hub item, the keys, MISP and the language model. This is correct: you connect them later.
If you store a key and your computer has no key store yet, the system asks for a password for a new key store. Choose one and keep it.

The installer makes one folder (`~/.local/opt/maltego-for-space`), the command `mfs` and one
desktop icon. It needs no administrator rights and it adds no permanent service. An update keeps
the version before it: `./install.sh --back` goes back to it.

### If you used the first version

The first version had the files `setup.sh` and `meteorstorm-transforms.mtz`. To change to this version, type `git pull` in its folder, then `./install.sh`.
Your graphs stay, and the actions of this version read them.

The five old actions stay in Maltego, but their program is gone. Remove them:

1. In Maltego, open the tab **Transforms** and click **Transform Manager**.
2. Find the old actions: **Show Parent PCE(s)**, **Show Parent Segment(s)**, **Show Parent Service(s)**, **Show Targets** and
   **Lookup Satellite Passes (n2yo)**. In the column **Location** they do not have "Maltego for Space".
3. Right-click each one and click **Delete**.

If you typed an n2yo key in a satellite of an old graph, the key is still in that file. Do not share the file. This version keeps keys only in the key store of the system.

## Connect Maltego

Do this one time.

1. Start **Maltego for Space** with the desktop icon. The service starts first, then Maltego.
2. In a terminal, type `~/.local/bin/mfs address`. Copy the line that it shows. It is an address on your own
   computer with a secret word. Do not share it. If others saw it, close Maltego and type `~/.local/bin/mfs address --new`.
   Then remove the hub item in Maltego and do these steps again with the new address.
3. In Maltego, open the tab **Home**. Scroll down in **Maltego Data Hub** to **Internal Hub Items**
   and click the large **+**.
4. Type `maltegoforspace` in **ID** and `Maltego for Space` in **Name**. Paste the address in
   **Seed URL**. Click **OK**.
5. Move the mouse to the new item **Maltego for Space** and click **INSTALL**, then **Yes**.
6. Maltego shows a certificate with the name "maltego for space, this computer only". This is the
   certificate of the service on your computer. Click **Trust**.
7. Click **Next** and then **Finish**. Maltego shows 41 entities.

Start Maltego with the icon each time. Without the service, the actions do not run.

## Learn it

[docs/training](docs/training/README.md) has guides with pictures for a person who has never used Maltego:
Maltego, METEORSTORM, Maltego for Space, the connection to MISP, and how to find, model and share an incident.

## The example

`scenarios/aa22-076-satcom/` is a worked platform: a SATCOM provider and its customers, from the
CISA and FBI joint advisory AA22-076A. It has 22 elements: 15 structural elements and 7 threats.
The installer puts the graph in the folder `Maltego for Space` in your home folder. Open it with the folder icon **Open** in Maltego. Read it from left
to right: environment, segment, service, asset, and then the threats.

Three more folders hold a hypothetical company with two simulated reports, a graph and packet captures for Wireshark:

- `scenarios/kestrel-orbital/`: a satellite operator and its ground station.
- `scenarios/harrowmere-shipping/`: a ship and its navigation network.
- `scenarios/tarnfell-aerial/`: a drone, its field station and its radio link.

The folder `scenarios/kestrel-platform/` has the platform of the satellite operator before the incident: two graphs, a packet capture, and a
practice network for Nmap that stays on your computer. Two more folders continue it:

- `scenarios/kestrel-site/`: the traffic of the site on a normal day, and the address sheet of the company.
- `scenarios/kestrel-incident/`: the full chain of the incident with a start graph, the traffic of the attack path, and practice files for Suricata and Elastic.

The folder `scenarios/corvane-relay/` has another hypothetical company: a relay satellite with a stranger on its channel. It has two simulated
reports, two graphs, two packet captures, and a recording of the channel for inspectrum.

The folder `scenarios/aldermoor-earth/` has one more hypothetical company: a satellite that heard a transmitter when no contact was planned. It has two
simulated reports, two graphs, three packet captures, a pass plan, and two invented orbits for Gpredict.

The folder `scenarios/fennimoor-deep-space/` has a hypothetical company with an unknown computer in its laboratory. It has two simulated
reports, two graphs, two packet captures, an inventory, and the record of a switch.

The folder `scenarios/calderbeck/` has a hypothetical company that connects its customers through satellite terminals. It has two simulated
reports, one graph, two packet captures, a login log, an address sheet, and three rules for Suricata.

The folder `scenarios/windlestraw/` has a hypothetical company that sells internet by satellite. It has two simulated reports, two graphs,
two packet captures, a simulated downlink, a firewall log, an address sheet, and a practice event for MISP.

The folder `scenarios/pellingthorpe/` has a hypothetical shipping company. It has two simulated reports, three graphs, three packet captures,
an address sheet, and two copies of one paper of the ship.

The folder `scenarios/brackenholm-shipping/` has a hypothetical shipping company. Its ship gets a false navigation signal. It has two simulated
reports, two graphs, two packet captures, a page with the words of the officer, and a small Python program.

The folder `scenarios/vannick-bay/` has a hypothetical watch room for ship traffic. Three ships are on its screen that were not there. It has two simulated
reports, two graphs, two packet captures, two simulated radar pictures, a list of stations, and a small Python program.

The folder `scenarios/ellerwick-air/` has a hypothetical air navigation company. Two aircraft jump on its screen to a false position. It has two
simulated reports, two graphs, two packet captures, and a small Python program.

The folder `scenarios/corrievale/` has a hypothetical company that inspects wind turbines with a drone. An airfield hears the serial number of this
drone in a place where it is not. It has three simulated reports, two graphs, three packet captures, and a small Python program.

The folder `scenarios/veldmark/` has a hypothetical satellite operator. Its satellite turns its camera away from the Earth, and the record names an
operator who did not send the command. It has three simulated reports, two graphs, two packet captures, and a log.

The folder `scenarios/ostrand/` has a hypothetical satellite operator. Its satellite restarts three times in one week, always while the
ground station talks to it. It has four simulated reports, two graphs, two packet captures, a reader for Wireshark, and a small practice
program in C with its two input files. The command format is invented.

The folder `scenarios/thornwick-launch/` has a hypothetical launch site. Its countdown stops by itself, because the telemetry of the
rocket looks too old. It has two simulated reports, three graphs, two packet captures, and a reader for Wireshark. The telemetry holds
only numbers without a meaning.

The folder `scenarios/skerrowmouth-and-marrowstone/` has two incidents in one port in one night. The harbor and the teleport are
hypothetical. It has six simulated reports and statements, three graphs, one packet capture, and ten seconds of a satellite link.
Each company has its own chain.

The folder `scenarios/ostlemere-orbital/` has a hypothetical satellite operator. A firmware update arrives in the satellite without an
error, and it is not the file that was released. It has two simulated reports, three graphs, two packet captures, and a small program
that puts the sent file together.

The folder `scenarios/corrieshaw/` has a hypothetical company with a balloon in near space that carries a phone network. The phones lose
their connection every ten minutes. It has two simulated reports, three graphs, and three packet captures.

The folder `scenarios/quendale-blackmere-corvantis/` has three incidents in one hour: a drone lands on a roof, an unknown device joins
the Wi-Fi of a ground station, and a satellite refuses a command. The three companies are hypothetical. It has seven simulated reports
and statements, one shared note, four graphs, and three packet captures. Each company has its own chain.

The folder `scenarios/veskerfell/` has a hypothetical deep space mission. The probe deletes a picture, because a false confirmation says
that the picture arrived. It has two simulated reports, three graphs, two packet captures, and a reader for Wireshark.

The folder `scenarios/hexwarrin/` has a hypothetical satellite operator. Its satellite moves out of the way of an object, and the supplier
says that it sent no warning. It has two simulated reports, three graphs, and two packet captures.

The folder `scenarios/false-time/` has four hypothetical teams, on a ship, in an aircraft, at a ground station and in a mission control,
that lose the same clock in the same minute. It has eight simulated reports, a statement, a letter, a shared note, five graphs, and four
packet captures. Each company has its own chain. The files contain no navigation signal.

The folder `scenarios/five-companies/` has five hypothetical companies, one in each of the five environments. Each has an incident in the
same week, and some of them use the same supplier. It has ten simulated reports, a statement, a letter, four connection logs, one file with
these four logs together, ten graphs, and five packet captures. Each company has its own chain.

To make a chain of your own, copy the folder `aa22-076-satcom`, edit `scenarios.yaml`, and run:

```bash
~/.local/bin/mfs build my-chain/scenarios.yaml my-chain/graphs
```

The builder checks each name, parent and target first. It stops with a clear message if one is wrong.

## Keys

Keys are stored in the key store of your system, never in a graph or a file:

```bash
~/.local/bin/mfs key set n2yo      # free key from https://www.n2yo.com/api/
~/.local/bin/mfs key list
```

`mfs key set` opens a small window. Paste the key there. The window tests the key before it stores it. On a computer
without a desktop, you type the key at a hidden prompt.

## MISP

1. Store a key that can only read: `~/.local/bin/mfs key set misp-read`. The key comes from **My Profile, Auth keys** in MISP.
2. Drag an entity to the graph, right-click it, and run **Connect to MISP**. Type the address.
3. If the certificate is not known, compare its fingerprint with the one from the person who manages MISP.

**Send Draft to MISP** needs a second key: `~/.local/bin/mfs key set misp-write`. It adds one event that is not published
and that only your organisation can see. This product cannot publish, change or delete an event.
Before you send, it writes the full text of the draft to a file, and says what goes to which MISP and who can see it. A draft is not shared. A person shares it in MISP: the
**distribution** decides who can see the event, also before it is published. The TLP mark is a rule for people. The program warns if the two do not agree.
The draft holds one object for each element, its parent or target as a relation, the taxonomy tags, the rule, the playbook, the sources with their
words, the TLP mark, and a record of the work. If MISP has a SCOR record of the same incident, you can add the relation to it.
**Compare with MISP** then reads the event again and must show 0 different elements. The other organisation runs **Open Incident Chain** on the event and gets the same chain.

Before a new incident starts, the program looks in your MISP for the same incident, by its name and its links. You can open what it finds, use it as
a source, or model the incident again. To use an event as a source, or to send a draft, your MISP must have the same version of the METEORSTORM taxonomy as
this program. If not, the program stops and says which version is there.

## Rubani, the copilot

Rubani is the Swahili word for the pilot of a ship or an aircraft. The desktop icon opens the window of Rubani beside Maltego.

1. The first time, choose a language model. There is no default:

   | Choice | Name of the key | Where your data goes, from the documents of the service (2026-12-27) | Test |
   | --- | --- | --- | --- |
   | Anthropic | `model-anthropic` | Stored in the United States. The model can run in any region | Tested with the real service |
   | DeepSeek | `model-deepseek` | The People's Republic of China | Tested with a simulated service only |
   | Google Gemini | `model-gemini` | Possible in each country where Google has facilities. With an unpaid account, Google uses your text to improve its products | Tested with a simulated service only |
   | Mistral | `model-mistral` | You select: European Union, United States, or no fixed region | Tested with a simulated service only |
   | OpenAI | `model-openai` | No standard region is given. You can select one for your project at the service | Tested with a simulated service only |
   | Qwen | `model-qwen` | You select: Singapore, China (Beijing), United States (Virginia), or the address of your workspace | Tested with a simulated service only |
   | Other service (address), with the OpenAI format | `model-compatible`, if the service asks for it | Ask the service | Tested with a simulated service only |
   | Local model (Ollama) | No key | Nowhere. It works without internet | Tested with one small model, `qwen2.5:3b`: it answers questions about a graph. It could not make a new incident |

   The list is in alphabetical order. It is not a recommendation. A model must be able to call functions for the five functions. See "Find an incident" for the
   web search of each service.

2. In Maltego, open a graph. In **Run View**, below **Machines**, start **Connect Rubani**. Rubani then follows the graph while you work.
3. Click an entity and type a question, for example `What is this?` Or click one of the three buttons for the next step.
4. The first question of each graph asks if you want to share this graph. A line in the window always shows the model and if
   data leaves the computer. **Stop sharing** ends it.
5. If Rubani proposes elements, a card shows them. They come on the graph only after you click **Accept**.

Data with the mark TLP:RED never goes to a service outside this computer. TLP:AMBER needs a second approval. Data without a mark
has no such stop: open **See the data** before you share it. Rubani reads your MISP only if you allow it for this graph. It cannot send, publish or delete.

The line below the text box shows the tokens of the open incident. Click it to see each function, each agent and the total, and to
set a limit. If the next request can go over your limit, Rubani asks first and sends nothing before your answer.

Each answer shows its tokens and the name of the model that wrote it. If a model declines a question, its service can answer with another of its models.
Check each answer: a small model on your own computer makes more mistakes than a large one.

### Find an incident

Click **Find an incident** and type a name or a topic, for example satellite jamming. The order is always the same:

1. **This computer and your MISP.** By name, topic, tag and date. No language model is used. You can open a record, or use an event as a source.
2. **The web.** Only your words and dates go to the service. The result is a list of incidents with a name, a date, one sentence and the sources. The sources come in
   this order: operator, government, security laboratory, press. A database only points to a report. The window says if there is only one independent source.
   An address that the search of the service did not give is not shown. A model wrote the names, dates, sentences and kinds of source, so check them.
3. **Public sources.** A list with address, content and access, checked on the date that the window shows. SPARTA and SPACE-SHIELD are catalogues of techniques, not lists of incidents.
4. **Your own link, PDF or text.**

After you click **Use this incident**, the program reads the pages. It names each page that refuses programs: add that one as a PDF. You then confirm the sources.

| Choice | Web search in this program | Test |
| --- | --- | --- |
| Anthropic | Yes | Tested with the real service |
| DeepSeek | Yes. Its documents give the search to the model `deepseek-flash` only, so that model searches | Simulated service only |
| Mistral | Yes | Simulated service only |
| OpenAI | Yes | Simulated service only |
| Qwen | Yes, if your model and address have the Responses interface | Simulated service only |
| Google Gemini | No. The service has a search, but its terms do not permit that a program reads the pages that the search finds | The other way is tested |
| Other service, local model, no model | No | The other way is tested |

The other way is the same for all: **Open a web search in your browser** opens DuckDuckGo with your words, and the list of public sources is there. You copy the links.
The program does not read the result of a search engine. Some services take a price for each search. See their price list.

### An incident through the five functions

Type the name of an incident of your record in the window of Rubani. It opens the incident at the first function. This needs no language model.
The functions come in this order, and the bar in the window shows where you are:

| Function | Result on the graph |
| --- | --- |
| 01 Concept of Operations | The root: PCE, SEG, SVC, AST |
| 02 Contextualized Threat Modeling | AN-THR |
| 03 Converged Detection Engineering | AN-ATT with its required data sources (RDS) and required signal sources (RSS) |
| 04 Incident Response Preparation | AN-DET with its RootA rule and playbook |
| 05 Adversary Management | AN-RES |

**Next** and **Back** show the next function or the one before. For an incident that is not in your record, click **Find an incident** (see below).
Its sources are public reports: links, a PDF, or pasted text. You confirm these sources. The model uses only them. The model proposes the result of one function at a time. The program checks it with the rules of that function and
refuses it with the name of the rule. You accept each result, and you confirm the root and the chain. If a report has no platform to enumerate, the
answer is "Nothing to model".

The free plan of Maltego gives an action at most 24 entities. The five functions work with more, because the accepted elements stay on this
computer. If you change a large graph by hand, select the changed part, at most 24 elements, and run **Check This Chain**. Do the same for the
other parts. The action adds the parts of the last 10 minutes, and names the elements that it did not compare, layer by layer.

Each element shows the words of the source that support it. The program looks for these words in the source. If no source states it, the window says so.

To test each detection rule on synthetic logs, give the program an Elasticsearch on this computer: `~/.local/bin/mfs rule-test http://127.0.0.1:9201`. It makes
its own index and deletes it again. Without it, the rule has the text NOT TESTED.

After function 05, two other agents can read the sources and the chain. The **Chain Reviewer** looks for statements that the sources do not support. The
**Lead Analyst** checks each published step, and signs the chain only if all steps comply. They cannot change the chain. If they find a fault, you can
return the function to the analyst with one click. A signature is the opinion of a model and does not replace a person. With **Model** you can choose a different model for each agent.

The steps of the functions and the task of each agent are Markdown files in the folder `skills/`. To use your own text, copy a file to
`~/.local/share/maltego-for-space/skills/` and change the copy. The program keeps the version and the checksum of each file that made a result.

**Learn** in the window leads you through the training guides and checks your steps on the real graph.

## Other AI programs (MCP)

The MCP server gives the same functions to each program that is an MCP client. Give the program this command:

```bash
~/.local/bin/mfs mcp
```

1. In Maltego, select all entities (Ctrl+A) and run **Share Graph with MCP Client**.
2. Ask the program: "Read the shared graph and find what has no detection."
3. If it proposes elements, run **Accept Proposed Elements** in Maltego and choose the ones that you want.

For an incident through the five functions, the program has `open_incident`, `next_step` and `submit_step`. It has no function to accept a result.
The files of `skills/` are resources and prompts of the server.

The program cannot change an open graph, and it cannot send, delete or publish. Data with the mark TLP:RED is never
given. Data with the mark TLP:AMBER needs your approval each time you share it. A chain without a
TLP mark has no such stop, so read the list in the window before you click **Yes**. To give also
the TLP:AMBER data of MISP and of your saved graphs, start the server with `~/.local/bin/mfs mcp --allow-amber`.

## How it is built

One local service answers Maltego on `127.0.0.1`, over HTTPS, with a certificate that is made at
the first start. The service refuses other computers, other users and web pages. It starts and stops
with Maltego.

## What is real here, and what is not

**The threats come from a public advisory.** The CISA and FBI joint advisory
AA22-076A describes possible threats to SATCOM networks and lists signs that
providers and customers can look for. It does not describe one incident. The
description of each of the seven threats in the example quotes the advisory.
Which element each threat targets is our model. One sign of the advisory,
traffic from the internet to closed group SATCOM networks, is not in the
example.

**The platform is not real.** The provider, its teleport, its customer sites and
its terminals are a representative SATCOM architecture, not any real
operator's. No company is named, and there are no addresses, hostnames,
accounts or indicators of any kind. Nothing here resolves to anything in the
world and nothing names a victim.

That separation is deliberate, and it is the whole method: the advisory says
what to look for, and the enumeration says where it lands on a platform. Keep it
that way in anything you author from this.

It ships as a **pilot, to gather public feedback**. Because every
threat quotes the advisory, you can check the mapping against the source
and tell us where it is wrong. That is the point of publishing it.

These parts can reach a network: the n2yo satellite pass lookup, the other satellite actions
(they send only NORAD numbers to celestrak.org, and nothing to NOAA), your MISP if you connect it, and the language model if you choose one that is not on your computer.

## Licence and trademarks

**PolyForm Shield 1.0.0.** Any purpose is a permitted purpose, except
providing a product that competes with this one. Use it, run it, modify it,
build on it internally, at no fee. You may not resell it, offer it as a paid
service, or use it to build a competing product. See `LICENSE`.

The licence covers the code. It grants **no rights in the marks**:
METEORSTORM, #maltegoforspace, SCOR, SCORP² and 303 Overwatch are reserved.
See `TRADEMARK.md`, which also says what you may do without asking.

[misp-meteorstorm]: https://github.com/MISP/misp-taxonomies/blob/main/meteorstorm/machinetag.json
[scorp]: https://start.ethicallyhacking.space
