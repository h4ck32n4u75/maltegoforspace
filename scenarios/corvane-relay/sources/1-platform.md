TLP:CLEAR
Corvane Relay, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC. No real frequency is given: each position is a distance from the center of a channel.

Corvane Relay operates one relay satellite, CORVANE-1, in a geostationary orbit. Remote clinics and rescue teams use it for voice calls where there is no telephone.

Places. The operations center is on land. The terminals of the clinics and of the rescue teams are on land, at many places. The monitoring receivers MON-1 and MON-2 are on land, at two different places and in two different networks. The satellite operates in geostationary orbit, and it can receive a transmitter from a very large part of the Earth.

Satellite. The relay service of CORVANE-1 has one transponder and four channels, channel 1 to channel 4. Each channel is 25 kilohertz wide. The transponder repeats each signal that it receives inside a channel. It does not check who sends it. It makes the signal stronger and sends it down on another frequency. No computer on board reads the content. The transponder cannot be changed in orbit. Satellite Operations can switch each channel on and off by command.

Channels. Channels 1 and 2 are for other customers. Channel 3 is for the clinics and the rescue teams. Channel 4 is free and is kept as a reserve.

Terminals. T-01 is the terminal of a rescue team. T-02 is the terminal of a clinic. T-90 is a test terminal in the building of the company. The approved setting for a call on channel 3 is the center of the channel, with a width of 12 kilohertz. The voice on channel 3 is not encrypted.

Links. The uplink of each channel carries the signal of a terminal to the satellite. The downlink carries the repeated signal to each receiver that listens on the channel.

Ground. Satellite control (192.0.2.20) passes on the telemetry of the satellite. Terminal management (192.0.2.40) passes on the transmit records of the terminals. Both send to the log server (192.0.2.50). The receivers MON-1 (192.0.2.31) and MON-2 (198.51.100.32) only listen to the downlink. They send their reports to the monitoring computer (192.0.2.10).

Services. The relay service carries the calls of the customers. The satellite control service operates the satellite and receives its telemetry. The channel monitoring service measures the signals on the downlink.

Records. Once each minute, the satellite reports if the transponder of channel 3 is on, its gain, its temperature and its number of faults. The normal gain is 110 decibels. Each approved terminal reports when it starts to transmit and when it stops, also with a wrong setting. Terminal management gives each record a number, in one series for all terminals. MON-1 and MON-2 report the start and the stop of each signal, with its center, its width and its level. MON-1 can also send its measurements of the channel as VITA 49 packets. All clocks use the same time. Nobody compares the reports of the receivers with the transmit records.

Teams. Satellite Operations operates the satellite and its channels. Security Operations operates the logs and the monitoring receivers and gets the alarms. It also keeps the open questions of an incident and looks for the answers. The Mission Lead decides for the company. Satellite Design and Engineering designs the next satellite.

If channel 3 cannot be used. Satellite Operations can move the clinics and the rescue teams to channel 4. Each customer then changes the setting of the terminal. There is no written plan for this move.

Duties. Corvane Relay reports each use of a channel without permission to the authority for radio, on the same day. Security Operations starts the clock. The Mission Lead approves the text before it is sent. The company does not search for a transmitter alone.
