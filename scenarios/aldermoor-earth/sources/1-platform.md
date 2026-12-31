TLP:CLEAR
Aldermoor Earth, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC. No frequency is given.

Aldermoor Earth operates two Earth observation satellites, ALDER-1 (training number 90011) and ALDER-2 (training number 90012). They take pictures of fields and forests. Both orbits are invented.

Places. The satellites operate in low Earth orbit. The operations center of the company is on land. The company has no antenna of its own. It rents time at the ground station Harl Point, hypothetical, on land at latitude 46.0, longitude -64.0, 60 meters above the sea. Another company owns and operates the station.

Satellites. The command receiver of each satellite listens for the command uplink. It reports three things: carrier lock, when it has found the radio wave of a transmitter; bit lock, when it can read zeros and ones; and the level of the signal. The on-board computer counts the accepted commands and the rejected commands. ALDER-1 checks the form and the number of each command. It does not check who sent it. ALDER-2 has the same design. This check cannot be added in orbit. The three rejected commands in the counter of ALDER-1 are from an old test.

Stored telemetry. Each satellite writes one line every 20 seconds, with the time, the two locks, the level, the two counters and the mode. Each line has a sequence number. The satellite keeps the lines in a memory and sends them down at the next contact that is planned for this. So a line can reach the ground many hours after it was written.

Links. The command uplink carries commands from a ground station to the satellite. The downlink carries telemetry and image data to the ground station.

Ground station. The antenna control computer (198.51.100.31) moves the antenna. The transmitter (198.51.100.32) sends with 200 watts in a planned contact, and with 0 watts at all other times. The monitoring computer (198.51.100.40) asks the transmitter for its power once each minute, with SNMP. The log server (198.51.100.50) receives the records of the antenna and the transmitter by syslog. The station uses the antenna for these satellites only when they are at least 10 degrees above the horizon.

Services. The command service sends commands to the satellites. The telemetry service receives their reports. The image service delivers pictures to customers.

Records. The station sends the telemetry (from 198.51.100.20) to the company (192.0.2.10). The company keeps the telemetry files on a disk. The pass plan is a text file with all planned contacts of both satellites: date, time, satellite, order and work. No program reads the pass plan, and nobody compares the telemetry with it. The station gives its own records to the company when the company asks.

Teams. Satellite Operations plans the contacts, sends the commands and compares the counters. Security Operations operates the logs and examines each event that nobody can explain. The Mission Lead decides for the company.

If a satellite is in doubt. Satellite Operations can compare the counters and the settings at the next contact, and load the last known settings again.

Duties. Security Operations starts the clock when it finds an event that nobody can explain. The other operators on the same frequency, the authority for radio and the Mission Lead get the times and the files on the same day.
