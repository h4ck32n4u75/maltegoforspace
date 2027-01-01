TLP:CLEAR
Windlestraw Satellite Internet, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC.

Windlestraw Satellite Internet sells two services: internet by a normal line, and one-way internet by satellite for places without a fast line.

Places. The station of Windlestraw, its subscribers and its customers with a normal line are on land. The satellite belongs to another company and is not in scope.

One-way service. A subscriber sends each question by a slow normal line to the station, and the station sends it into the internet. The answer comes to the station and goes down by satellite, because it is large. Everything that a subscriber sends passes the station, so the station can know what a subscriber asked for. The signal that comes down is the downlink. It covers a very large area, and each receiver in this area gets all of it. The packets in it are not encrypted. Each packet has the number of one receiver, and an honest receiver keeps only its own packets.

Form of the downlink. The station puts internet packets into an MPEG transport stream with the MultiProtocol Encapsulation (MPE). Data has the packet identifier 0x100. Empty transport packets have 0x1fff.

Subscribers. The subscribers have the addresses 203.0.113.0/24. The clinic has the address 203.0.113.77 and the receiver 02:00:00:00:00:77. Its router has a firewall. Rule 9 of the firewall: a packet that nobody asked for is dropped, and no answer is sent. The clinic runs no server. The addresses 203.0.113.12 and 203.0.113.41 belong to two other subscribers.

Customer with a normal line. A research institute has the addresses 198.51.100.0/24. Its public web server is www.institute.example (198.51.100.80).

Services. The download service carries packets from the internet to the address of a subscriber. The internet access of the clinic receives by satellite and sends by a normal line. The internet access of the institute uses a normal line in both directions.

Records. The firewall of the clinic writes a log, which stays at the clinic for seven days. The station keeps no record of connections that a subscriber never answers. The institute does not keep its DNS questions or its packets. A recording is made only for one incident, and the responsible person approves it.

Teams. The Mission Lead decides for the company. Satellite Operations operates the station and the downlink. Security Operations operates the logs and speaks with the subscribers and the customers.
