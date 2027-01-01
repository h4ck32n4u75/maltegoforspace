TLP:CLEAR
Vannick Bay Vessel Traffic, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC.

Vannick Bay Vessel Traffic watches the ships in a bay and warns the port. The bay, the shore and the sea cable are invented.

Places. The bay is at latitude 33.0 and longitude -38.0. The watch room and two receivers are on the shore of the bay. A closed area lies beside a sea cable, about 8 nautical miles from the receiver VB1. No ship may enter it. Between the closed area and VB1 there is only water. Radar satellites of another organization take pictures of the bay from low Earth orbit. The company does not operate them.

Ship messages. Ships report their number, position, course and speed by radio with AIS, the Automatic Identification System. A message has no signature. The company does not operate the ships.

Own receivers. VB1 (192.0.2.21) stands at the north point and VB2 (192.0.2.22) at the south point. They hear the radio messages of the ships and send each one to the watch room (192.0.2.40) in UDP packets, over the network of the company. Their usual range in this exercise is 40 nautical miles. They do not write how strong a signal was.

Shared feed. Other stations also hear ships and share the messages through the internet. The feed gateway (198.51.100.40) opens a TCP connection to the server of the feed (203.0.113.50) and passes each line on. Each line has a label with the name of the station and the time. The gateway accepts every line with a correct checksum. It does not compare the place of the station with the place of the ship. The operator of the feed writes the list of the stations. The company has never checked this list. Station ST-014 is the neighbor of the company. Station ST-117 is an outside station far to the east.

Traffic display. The software in the watch room shows every ship message in the same color. It does not show which receiver or station heard the ship.

Services. The ship traffic picture puts the messages from all sources into one picture for the duty officer. The satellite picture service gives the watch room a radar picture of the bay, when a satellite passes. The company does not buy AIS data from satellites.

Records. Security Operations can search the messages of the own receivers. The lines of the feed are recorded, but nobody compares them with the own receivers.

Teams. The Mission Lead decides for the company. The duty officer watches the bay and decides about the patrol boat. In the response procedures, the duty officer has the role Satellite Operations. Security Operations operates the gateway, the networks and the records. Satellite Design and Engineering chooses and changes the receivers and the display.

Duties. The company tells the operator of the feed and the owner of a station about false messages within 24 hours after it becomes aware. The Mission Lead approves each statement to the press.
