TLP:CLEAR
Veskerfell Deep Space, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. The story takes place in the year 2036. All times are UTC. This text describes the platform as it was on 2036-05-17 at 08:05.

Veskerfell Deep Space operates one probe, a spacecraft without people. Some weeks ago the probe flew past an asteroid of the Trojan group. The flyby took a few hours and cannot be repeated. Since then the probe sends its pictures to the Earth. The probe is not the NASA spacecraft Lucy, and the flyby is invented.

Objective. Every file that the probe makes stays on board until mission control has it complete. The probe obeys only the true mission control.

Places. The probe is on its own path around the Sun, near an asteroid. It is in no orbit around a planet or a moon. On 2036-05-17 it is 868 million kilometers from the Earth, 5.8 times the distance between the Earth and the Sun. A radio signal needs 48 minutes and 14 seconds for one way, and 96 minutes and 28 seconds there and back. Mission control is on land, in a building of Veskerfell. The ground station is on land in a different place. It belongs to a service provider.

Probe. The probe has a camera, a recorder that stores the files, an antenna, and software for the file transfer. The memory of the recorder is small. Each picture is a file with a number, and the numbers rise by one with each file. The probe can fly for days without a command. Its software can be changed by radio, slowly. Its computer and its recorder cannot be changed.

File transfer. The probe sends a file in pieces of 1,000 bytes with the CCSDS File Delivery Protocol (CFDP). Mission control asks for missing pieces. When mission control has the full file, it sends the message Finished. The probe confirms this message in less than one second, closes the file and deletes it from the recorder. The probe does not answer a question about a file that it has closed. A second setting is on board: the probe keeps each file until a separate command deletes it. This setting was not in use, to save time and memory.

Bundles. The messages travel in bundles (Bundle Protocol, version 7). A bundle can wait at each place on its way. The nodes have numbers: mission control is node 10, the station node is node 20, the probe is node 30. The file transfer has the service number 1. The station node is a computer in the ground station. It takes bundles from the ground, keeps them until the antenna sees the probe, and sends them. It does the same in the other direction.

Proof on the radio link. The station adds a proof to everything that it transmits, and the probe checks this proof. The station gives this proof to every bundle that the station node has accepted. The probe does not check who made the bundle. An integrity block for bundles (BPSec) exists as a standard, and Veskerfell did not use it.

Network on the ground. Mission control and the station node are connected over a network on the ground. A session starts with the name of the node. The station node did not ask for a certificate. The test network of a partner is connected to the same station node, to test new software. The inside of this test network is not described here.

Address plan. Mission control, node 10: 192.0.2.10. This is its only address. Station node, node 20: 192.0.2.20. Test network of the partner: 198.51.100.0 to 198.51.100.255.

Services. The picture service returns the pictures of the probe to mission control. The command and health service sends commands to the probe and receives its health data.

Radio. The link uses X-band. The large antenna of the station sends and receives. The Sun was 49 degrees away from the direction of the probe.

Records. Mission control writes a file transfer log and a command log. The station node writes a session log, with the time, the name of the node and the address of each session. The probe sends a list of the files that it holds when mission control asks for it.
State of the records, in the words of their owners. Mission control: "The file transfer log is Available. Security Operations receives it at once." The provider: "The session log is Partial. We hold it, and we send it once a day." Mission control about the list of held files: "It is Partial. Each line is at least 48 minutes old when we read it."

Teams. The Mission Lead decides. Mission control operates the probe, and in the response procedures it has the role Satellite Operations. Security Operations operates the accounts and the logs of Veskerfell. The provider operates the station and the station node. Design and Engineering writes the next version of the flight software.

If the station holds the bundles of node 10. Mission control then cannot send commands to the probe. The probe continues to fly and to send its files.
