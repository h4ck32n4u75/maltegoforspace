TLP:CLEAR
Corrieshaw Stratospheric, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC. This text describes the platform as it was on 2026-11-18 at 19:30.

Corrieshaw Stratospheric flies one balloon that carries a base station of the mobile network (LTE, also called 4G). The balloon replaces the telephone cable of a mountain valley, which a storm has cut. The phones of the valley have no other network. The place of the valley is invented and is not given.

Objective. The phones in the valley keep their connection for the full mission. The base station obeys only the true core gateway. If a connection is lost, the company can find the cause from its records.

Places. The balloon floats at a height of 24 kilometers, far above the height of airliners and below every orbit. It has a planned place above the valley. The ground station of Corrieshaw is on land, near the valley. The core gateway is on land, in a building of the mobile operator. The balloon uses the signals of navigation satellites to know its position. Corrieshaw does not operate these satellites.

Balloon. The balloon carries the base station with its software and the balloon end of the backhaul radio link. The base station speaks to the phones over the LTE radio signal. It keeps the tunnel records: one table with the tunnel numbers of each connected phone. Without its record, a phone has no connection. When a message says that a tunnel does not exist at the other end, the base station deletes the record of this tunnel at once.

Backhaul. The path between the base station and the core gateway is called the backhaul. Its first part is the backhaul radio link, from the balloon to the ground station. The base station encrypts what it sends down, and the security gateway in the ground station decrypts it. In the other direction, the security gateway encrypts and the base station decrypts. The encryption is IPsec. From the security gateway, the traffic is not encrypted. It goes through the switch and the station router, and then over a cable to the core gateway. The tunnels have the format GTP and use UDP port 2152.

Ground station. The equipment is in one locked room. The switch connects the devices of the room. The station router is the only way from the room to the core gateway and to the internet. The measuring server gets a copy of all traffic between the security gateway and the station router, and calculates how good the network is. It receives this copy on a copy port. Its management connection is a second connection, on the network of the room. The management connection can send. Once a minute the measuring server sends a report to the management computer of Corrieshaw. The maker of the measuring server, a different company, can log in to the server for support. It uses a relay on the internet that it operates itself. The network sensor is a small computer that only records.

Decision about the encryption. The operator may end the encryption before the core gateway if the rest of the path is trusted. Corrieshaw decided to trust the room, because it is locked.

Address plan.
Station router: 192.0.2.1, hardware address 02:00:00:00:00:01.
Security gateway: 192.0.2.2, hardware address 02:00:00:00:00:02.
Measuring server: 192.0.2.50, hardware address 02:00:00:00:00:50.
Name server of the station: 192.0.2.53.
Base station: 198.51.100.20.
Core gateway of the mobile operator: 203.0.113.10.
Management computer of Corrieshaw: 203.0.113.40.
Phones: 10.45.0.2 to 10.45.0.97.
A true packet of the core gateway arrives in the room through the station router.

Services. The mobile data service carries the data of the phones between the valley and the core gateway. The flight control service keeps the balloon near its planned place. The network measuring service calculates the quality of the network.

Records. The base station counts lost packets on the way up to it, measures the signal of the phones, and counts the messages that it receives. Security Operations receives these counters. The network sensor records all packets on the clear side of the security gateway and on the management connection of the measuring server. Security Operations can ask for a recording, but it does not receive the message type, the internet address and the hardware address of each tunnel message as a record. The maker of the measuring server keeps the login record of its relay. The maker has not said if Corrieshaw can receive it. The core gateway counts the messages that it sends. The mobile operator keeps this counter and reads it when Corrieshaw asks.
State of the records, given by Security Operations: the counters of the base station are Available. The record of the network sensor is Partial, because the three fields are missing. For the login record of the relay, no state was given.

Teams. The Mission Lead decides. The flight team moves the balloon. The network team operates the base station, the backhaul and the room, and in the response procedures it has the role Satellite Operations. Security Operations operates the accounts, the sensor and the logs. Design and Engineering builds the next balloon.

If the measuring server is off the network. The phones keep their connection. Only the quality reports stop.
