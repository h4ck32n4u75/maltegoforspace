TLP:CLEAR
Harrowmere Shipping, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real.

Harrowmere Shipping operates one cargo ship, HARROWMERE TERN. The ship uses satellite navigation and satellite communications for its operation.

Places. The ship operates on the open sea, on a planned track in the Atlantic Ocean, at latitude 49.5 and longitude -10.5 at the time of the incident. The fleet operations center is on land in Ireland, at latitude 52.0, longitude -8.0. A communications satellite in geostationary orbit connects the ship and the fleet operations center. The navigation satellites are in medium Earth orbit. Harrowmere Shipping does not operate the communications satellite or the navigation satellites. It uses their signals.

Ship, navigation. Two satellite navigation receivers, receiver 1 and receiver 2, each with its own antenna, calculate the position of the ship. Receiver 1 has the address 192.0.2.11 and the source identification GP0001. Receiver 2 has the address 192.0.2.12 and the source identification GP0002. A gyrocompass (192.0.2.21) gives the heading, a speed log (192.0.2.22) gives the speed through the water, and an echo sounder (192.0.2.23) gives the depth. The electronic chart system (192.0.2.31) shows the position on the chart and gives the planned track to the autopilot. The autopilot steers the ship so that the position on the chart stays on the planned track.

Ship, navigation network. All of this equipment sends its data on one Ethernet network, the navigation network, as multicast datagrams in the format of IEC 61162-450. Each datagram holds a source identification, a line count and one or more NMEA 0183 sentences in plain text. The format has no authentication. The electronic chart system accepts each datagram that has the source identification of the selected receiver. It does not compare the source identification with the address of the sender.

Ship, voyage planning computer. The voyage planning computer has two network connections. One is on the navigation network (192.0.2.50), and it sends the planned route to the electronic chart system. The other is on the ship business network (198.51.100.50), and it gets chart updates from the fleet operations center through the satellite terminal. It has no function that sends position data. The program for chart updates on this computer installs the updates.

Link. The satellite terminal on the ship connects the ship business network to shore through the communications satellite in Ku-band. The signals of the navigation satellites arrive at the two receivers in L-band.

Shore. The chart update server, updates.harrowmere.example, at the fleet operations center gives chart updates to the ship.

Services. The positioning service gives position, course and time to the navigation network. The track control service steers the ship on the planned track. The voyage planning service prepares the route and gets the chart updates. The satellite communications service connects the ship and shore.

Records. The network recorder of the navigation network keeps a full packet capture of the last 72 hours on the ship. It is not sent to shore. The satellite terminal keeps a packet capture of the last 72 hours of the ship business network on the ship. The firewall of the ship business network writes a connection log with the time, the source address, the destination address, the server name and the number of bytes. This log is in Elastic at the fleet operations center within ten minutes. The voyage planning computer writes a log of installed programs, and it is in Elastic within ten minutes. The two receivers measure the signal strength of each satellite and send it on the navigation network in the GSV sentence, so it is only in the capture on the ship. The electronic chart system writes an alert log, and it is kept on the ship.

Teams. The Master of the ship decides on board. The officer of the watch navigates the ship. Fleet Operations supports the ship from the fleet operations center. Security Operations is at the fleet operations center, operates the identities, the firewall and the logs, and can reach the ship only through the satellite communications service. The Mission Lead at the fleet operations center decides for the company. Design and Engineering designs the networks and the systems of the ship.

If the electronic chart system or the position is not reliable. The officer of the watch steers by hand, and uses radar, visual bearings and the echo sounder. The ship also carries paper charts of the planned route. The officer can select receiver 2 as the position source at the electronic chart system.

If the voyage planning computer is disconnected. The electronic chart system keeps the last route and the last charts, and the officer can type a new route at the electronic chart system. No function of navigation stops. Security Operations keeps a protected image of the voyage planning computer, one copy on the ship and one on shore. Design and Engineering restores it.

Duties. Harrowmere Shipping has its seat in Ireland and is in the scope of the NIS2 directive. Security Operations starts the clock when the company becomes aware of a significant incident: an early warning within 24 hours, an incident notification within 72 hours and a final report within one month. The Mission Lead approves each text before it is sent.
