TLP:CLEAR
Pellingthorpe Marine, incident report of 2026-10-12. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. Three papers of MV Example Teal were on a public website: a crew list, a cargo list and a port plan. The company first suspected the crew or malware on the ship. The captain said that nobody on board had sent them. The recordings show no sign that the papers left the ship over the network. They came to the ship as email without encryption, and the published port plan was most probably read from the satellite signal.

Timeline.
2026-10-05 12:00. The ship collected the email with the crew list.
2026-10-06 12:00. The ship collected the email with the cargo list.
2026-10-07 12:00. The ship collected the email with the port plan.
2026-10-05 to 2026-10-07. The gateway recorded all traffic of the ship. The provider recorded the frames for this ship and some other customers at its station.
After 2026-10-07. The company was told that the three papers are on the website papers.example. It has a copy of the published port plan. The time of the publication is not known.
2026-10-12. The email program used TLS on port 995 for the first time. The company tested the collecting of email with the same port plan.

What was found. In three days, the ship talked with three computers: the mail server, the weather service and the DNS server. It sent four papers to the office: three noon reports and one order for stores. None of the four was published. The published port plan has 520 bytes of zeros after byte 318. In the recording of the provider, the port plan was cut into three fragments, and the one in the middle has these 520 bytes. The copy of the office and the copy of the ship are whole.

What is not confirmed. No recording shows that a person received the downlink. That a listener received it, with losses, explains the hole best, but it is a candidate and not a confirmed threat. If there was a listener, the identity, the place and the purpose are not known. It is not known who published the papers. The person who listened and the person who published can be two persons.

Other explanations that were examined.
Malware or a person on board, over the network. No connection to an unknown computer, and no published paper in the outgoing traffic. The weather traffic is encrypted, so the report says "no sign" and not "impossible".
A person who carried the papers off the ship. The recordings cannot show this. It does not explain the hole.
A person at the provider. The recording at the station has no lost fragment. A copy from there would normally have no hole. Between the office and the station, no router may cut the packet, because it has the mark Don't fragment. This is less probable, and not excluded.
The other two papers have no hole. For them, only the direction and the date fit.

Lessons and decisions of the company. All email to the ship since the first day of this email program is treated as read. The company stopped email without TLS at the gateway, and agreed on voice for urgent messages before that. The way to send email gets the same change and its own test. The gateway accepts then only email with TLS, in both directions. The password of the ship is changed. The crew, and the customers whose data was in the papers, are told. The company asks the provider in writing if the link can be encrypted.
