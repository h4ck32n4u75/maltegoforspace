# Tarnfell Aerial Survey, a hypothetical company for training

**Nothing here is real.** Addresses are 192.0.2.x, which is reserved for examples, and hardware addresses are locally administered.
The drone, its position and the incident are invented. Tarnfell Aerial Survey has no relation to a real company with this or a similar name.

The drone stops obeying the pilot and flies home, and the pilot suspects radio jamming. The packets show a different cause.

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani |
| `captures/tarnfell aerial, 1 field network.pcap` | The field network at the radio gateway, 09:59:00 to 10:02:30 UTC, MAVLink 2 in UDP |
| `captures/tarnfell aerial, 2 field wi-fi.pcap` | The Wi-Fi of the field station, 09:11 to 10:04 UTC, IEEE 802.11 management and key exchange frames |
| `graphs/tarnfell aerial (training).mtgx` | The start graph for Maltego: the equipment and its links, from report 1 |
| `graphs/tarnfell aerial, result of the packets.mtgx` | The same graph with the unknown device and its two links, in red |
| `wireshark/mavlink_2_common.lua` | The plugin for MAVLink |
| `make_captures.py`, `make_graphs.py` | Make the captures and the graphs |

The behavior of the drone was tested: the same messages were sent to ArduCopter 4.7.3 in the ArduPilot simulator, on one computer, with no real drone.

## Wireshark needs a plugin for MAVLink
Wireshark does not read MAVLink without a plugin. The plugin is `wireshark/mavlink_2_common.lua`, made with the generator of the MAVLink project (https://mavlink.io/en/guide/wireshark.html), MIT license. The installer copies it to the folder `Maltego for Space`.
1. In a terminal, copy the plugin to the folder where Wireshark looks for it:
   ```
   mkdir -p ~/.local/lib/wireshark/plugins
   cp ~/"Maltego for Space"/mavlink_2_common.lua ~/.local/lib/wireshark/plugins/
   ```
2. In Wireshark: Analyze, Reload Lua Plugins. The column Protocol then shows MAVLink. If it does not, look at Help, About Wireshark, Folders: the line "Personal Lua Plugins" shows the correct folder.

Capture 2 needs no plugin.

## Filters for Wireshark

| Question | Filter | Result |
|---|---|---|
| Is it jamming? | `mavlink_proto.msgid == 109` | RADIO_STATUS: the signal and the noise stay the same before and after 10:00:00 |
| Does the laptop still send? | `mavlink_proto.msgid == 0 && ip.src == 192.0.2.10` | One heartbeat each second, for the full time |
| What did the drone say? | `mavlink_proto.msgid == 253` | "GCS Failsafe" at 10:00:05 |
| Who changed a parameter? | `mavlink_proto.msgid == 23` | One message: 192.0.2.77, system ID 255, MAV_GCS_SYSID = 99 |
| Who uses the system ID 255? | `mavlink_proto.sysid == 255` | Two addresses: 192.0.2.10 and 192.0.2.77 |
| Who made the Wi-Fi stop? | `wlan.fc.type_subtype == 12` | 64 frames with the address of the access point, but 29 dB weaker than its beacons |
| Who joined? | `eapol` | The laptop at 09:12:06.9, and 02:5e:10:77:31:c4 at 09:31:40 |
