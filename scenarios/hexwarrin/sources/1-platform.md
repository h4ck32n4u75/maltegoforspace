TLP:CLEAR
Hexwarrin Imaging, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC. This text describes the platform as it was in the night of 2026-12-28.

Hexwarrin Imaging operates three Earth observation satellites, HEXWARRIN-1, HEXWARRIN-2 and HEXWARRIN-3. They take pictures for customers. HEXWARRIN-2 has the training number 90011.

Objective. A satellite moves only for a checked reason, and each true collision warning gets an answer in time.

Places. The satellites are in orbit around the Earth, at a height of about 620 kilometers. Mission control is on land, in a building of Hexwarrin. The ground station is on land in a different place. The places are invented and are not given.

Supplier. Marrenfold Conjunction Data, hypothetical, calculates close approaches of objects in orbit for many customers. When two objects come too close, it sends a warning, the Conjunction Data Message. The warnings come over the internet. The supplier numbers its messages over all customers, and the numbers rise.

Path of a warning. The web server of Hexwarrin receives the warning from the internet, ends the encryption and passes the message to the warning intake. The web server writes the address of the sender into the line X-Forwarded-For. It deletes each such line that comes from outside and writes its own. The warning intake checks one thing: the secret key of the supplier. A message with a correct key goes to the planning software. The intake writes the address of the sender into its log, but it does not compare it with a list. A message with a wrong key raises an alert.

Planning software. The planning software decides if a satellite must move. Its limit is a probability of collision of 1 in 10,000. Above the limit, it plans a burn, a short use of the thruster, and sends the command to the ground station. In office hours, a person compares the warning with a second source and approves the burn. Outside of office hours, no approval is necessary and no comparison is made.

Satellite. Each satellite has a thruster and counts its starts and seconds. A receiver on board measures the position. From it the satellite calculates the mean height of a full orbit, without the normal ups and downs. The satellite writes down what it does and sends this memory at the next pass.

Ground station. The station sees a satellite for some minutes in each pass. It sends commands and receives data. It removes the encryption of the radio link and passes the data to mission control, as CCSDS space packets in UDP, port 10025. It measures the time of the first signal of the satellite in each pass and compares it with the predicted time.
Numbers of the packets (APID): 101 state of the satellite, 102 answer to a command, 103 memory of the time between two passes, 200 command to the satellite, 900 report of the station.
In this exercise the content of the packets is readable text. A real satellite sends numbers.

Address plan. Mission control: 192.0.2.10. Ground station: 192.0.2.20. Planning software: 192.0.2.30. Warning intake: 192.0.2.40. Web server, inner side: 192.0.2.41. Supplier: 203.0.113.25. The supplier has no other address.

Services. The collision avoidance service receives warnings and moves a satellite when necessary. It uses the intake, the planning software, the command link and the thruster. The satellite control service sends commands and receives the state of the satellites. The picture service delivers the pictures.

Links. The radio link connects the ground station and the satellites. The connection to the supplier goes over the internet.

Records. The intake log has the time, the address of the sender, the result of the key check and the number of each warning. The planning log has each decision, but it does not say that no person was asked. The station writes the time of each first signal. The supplier has a list of all messages that it sent. The supplier has not said if Hexwarrin can receive this list.
State of the records, given by Security Operations: the intake log is Available. The planning log is Partial. The time of the first signal is Available. For the list of the supplier, no state was given.

Teams. The Mission Lead decides. The flight team calculates the orbits and operates the satellites, and in the response procedures it has the role Satellite Operations. Security Operations operates the accounts, the web server and the logs. Design and Engineering writes the next version of the planning software.

If the automatic burn is switched off. The warnings still arrive. A person must read each one and decide in time.
