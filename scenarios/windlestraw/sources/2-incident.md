TLP:CLEAR
Windlestraw Satellite Internet, incident report of 2026-11-24. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. Malware on a computer of the institute sent files to the address of the clinic and received orders from this address. The clinic did not send these answers. An unknown adversary answered with the address of the clinic.

Timeline.
Before 2026-11-24. The institute found malware on the computer 198.51.100.23. It asked Windlestraw to cut the clinic off. The clinic said that it has no server.
2026-11-24 08:55 to 11:25. The institute recorded the traffic at its edge, Windlestraw recorded the downlink at its station before the uplink, and the clinic recorded the outside of its router. The packets that the clinic sends pass the station by another cable, and nobody recorded that cable. The responsible persons approved the three recordings.
2026-11-24 09:10, 10:10 and 11:10. The malware asked for the name news-mirror.example, got the address 203.0.113.77, and sent a part of a file to port 10080 of this address. Each time an answer with an order came back about 0.31 seconds after the question.
2026-11-24, the same times. The firewall of the clinic dropped 21 packets for port 10080. No packet with the source port 10080 left the clinic.
2026-11-24 09:40 and 11:02. A person at the clinic read the public web page of the institute. These packets left the clinic, and the same packets arrived at the institute.

What is known about the adversary. The identity and the purpose are not known. The adversary controls the name news-mirror.example, reads the packets of the malware on their way, and can send packets with the address of another person. It is not confirmed how the adversary reads the packets. A receiver in the area of the downlink fits best. A reader on the ground between the institute and the station is not excluded. It is not known which network let the false address out.

Other explanations that were examined.
A server at the clinic. The recorder at the router sees packets in both directions, and no answer from port 10080 left by this connection. The firewall log agrees. The report excludes this cause.
An infected computer at the clinic. The same fact speaks against it. The report excludes this cause for the three connections.
A second connection of the clinic. The clinic states that it has no other connection. Windlestraw did not test this.

Lessons and decisions of the company. The clinic stays connected. The institute takes the infected computer out of its network and blocks the name. The station stops packets for port 10080 of the clinic before the uplink. This quarter, the station gets a filter: it sends no packet into the beam that no subscriber asked for. A record of unanswered connections at the station is planned, and Security Operations owns this gap. The institute owns two gaps: it keeps no DNS record and no record of the answers that arrive. Encryption for each subscriber comes later, because it needs new receivers. Until then, open downloads can be read. A person who reads on the ground before the station is not stopped by the filter. The Mission Lead owns this risk.
