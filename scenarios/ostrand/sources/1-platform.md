TLP:CLEAR
Ostrand Space, platform description. SYNTHETIC: a hypothetical company for training, simulated data. No fact here is real. All times are UTC.

Ostrand Space operates one small satellite that measures the air and the sea.

Places. The satellite operates in low Earth orbit, with about 14.9 orbits in a day. Mission control and the ground station are on land in Sweden, at latitude 62.0, longitude 16.0. The ground station belongs to a station company, and other satellites use it too.

Addresses. Commands go from mission control (192.0.2.10) to the shared ground station (192.0.2.50). A partner uses the same station (192.0.2.77). The partner has its own satellite. It has no reason to send commands to the satellite of Ostrand Space.

Envelopes. Each command travels in a command envelope. The envelope format is invented for this exercise. It is not a CCSDS frame and not the format of a product. The outside of the envelope gives the satellite, a number and the size of the envelope. Inside is the command, and it is encrypted. Then come a seal and a checksum. The seal shows if somebody changed the envelope or made it without the key.

On board. The Envelope Guard is a program on the on-board computer. It opens each command envelope and checks it, before any other program on board sees the command. It counts accepted and rejected commands. The counters are kept when the computer restarts. A watchdog starts the computer again if it stops. After a restart, the instrument is switched off for one hour, as planned for such a case.

Services. The command service brings commands to the satellite. The telemetry service sends the state of the satellite to the ground each ten seconds during a pass: the uptime, the accepted commands, the rejected commands and the number of restarts. The measurement service delivers the data of the instrument.

Operation. In each of these passes, mission control sends ten commands. The same commands worked for months.

Records. The station writes one line for each envelope that it gets, with the time, the sender, the stated size and the real size. It transmits each envelope and does not compare the two sizes. A recorder on the cable in front of the station keeps the envelopes. Mission control keeps the telemetry. Security Operations can search the lines of the station in Elastic.

Teams. Satellite Operations operates the satellite. Security Operations operates the networks and the logs. Design and Engineering owns the programs on board, and has a copy of the on-board computer on the ground. The Mission Lead decides.
