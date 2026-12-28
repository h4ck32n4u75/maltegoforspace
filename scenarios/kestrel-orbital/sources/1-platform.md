TLP:CLEAR
Kestrel Orbital, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real.

Kestrel Orbital operates one Earth observation satellite, KESTREL-1 (training number 90001), in a low Earth orbit with an inclination of 97.5 degrees and about 15.1 orbits in a day.

Places. The operations center and the ground station are at one site in Nevada, United States, at latitude 40.0, longitude -118.0. The operator controls this site. The satellite operates in low Earth orbit.

Ground segment. The remote access gateway is an OpenVPN device with the name vpn.kestrel-orbital.example and the address 203.0.113.30. Staff and one maintenance supplier use it to reach the station control network. Its VPN port 1194 and its administration page on port 8443 can be reached from the internet. The station control server stores the pass configuration: antenna schedule, uplink frequency and transmitter power. The station control software on this server sets the transmitter before each pass. The antenna and the transmitter send commands to the satellite and receive its telemetry. The mission control software prepares the commands and shows the command verification.

Link. The uplink carries commands from the ground station to the satellite in S-band. The downlink carries telemetry in S-band and image data in X-band.

Satellite. The command receiver of the satellite receives the uplink and reports carrier lock and signal level in telemetry. The on-board computer checks each command, counts the accepted commands and keeps a log of rejected commands. It sends the command counter and this log to the ground in telemetry.

Services. The remote access service gives staff and the supplier access to the station control network. The station control service configures and operates the antenna and the transmitter for each pass. The command service sends commands to the satellite. The telemetry service receives the state of the satellite. The image service delivers image data to customers.

Records. The remote access gateway writes an authentication log. The same log records each connection from the gateway to a server of the station control network. The station control server writes a configuration change log. Each record of the configuration change log has the time, the account, the name of the setting, the old value and the new value, and it is in Elastic within one minute. The station records the forward power of the transmitter. The station has a radio monitor for the uplink band. The radio monitor is a receiver at the station and writes the radio monitor record. The Security Operations Center receives the authentication log and the configuration change log in Elastic and can search both. The forward power record and the radio monitor record are kept at the station and are not in Elastic. The administration page of the gateway writes no log.

Teams. The Mission Lead decides. Satellite Operations operates the satellite, the link and the station. Security Operations operates the identities, the networks and the logs.

Accounts. The accounts of the staff are enabled at all times. The account of the maintenance supplier is necessary only for planned maintenance. Security Operations can disable an account on the gateway and end its session. Security Operations can also disconnect the gateway from the station control network. Then nobody has remote access, but the operations center can still command the satellite, because it is at the same site and does not use the gateway.

Pass configuration. The approved transmitter power is 200 watts. Satellite Operations keeps a protected copy of the approved pass configuration that is not on the station control server. The station control software reads the pass configuration one time, 5 minutes before each pass. A later change has an effect only at the next pass. The Mission Lead approves each planned change of the pass configuration.

If the station control server is offline. The antenna and the transmitter operate only through the station control software. There is no manual control of the transmitter power. Two different teams do the recovery. Security Operations restores the server and its software from a protected backup. When the server operates again, Satellite Operations loads the approved pass configuration. A pass that begins before that is lost for commands and telemetry, and Satellite Operations moves the commands to the next pass.

Duties. Kestrel Orbital gives service to customers in the European Union and is in the scope of the NIS2 directive. Security Operations starts the clock when the company becomes aware of a significant incident: an early warning within 24 hours, an incident notification within 72 hours and a final report within one month. The Mission Lead approves each text before it is sent.
