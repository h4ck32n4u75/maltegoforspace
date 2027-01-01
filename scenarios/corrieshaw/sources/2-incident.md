TLP:CLEAR
Corrieshaw Stratospheric, incident report of 2026-11-18. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. From 19:30, every ten minutes, all phones in the valley lost their data connection for some seconds. False tunnel errors caused this. The measuring server in the ground station sent them to the base station in the name of the core gateway. The base station believed them and deleted its tunnel records. An unknown adversary used the measuring server. Nobody was hurt, and the balloon was not damaged.

Timeline.
2026-11-18 17:52:40. The measuring server opened a connection to the name support-relay.example, address 203.0.113.177, on port 443. The connection used SSH. It ended at 17:57:08.
2026-11-18 19:30:00. All 96 phones in the recording lost their connection in less than half a second. Each phone was back after 4 to 13 seconds.
2026-11-18 19:40:00. The same failure. After that it came every ten minutes, and the last one was at 20:50.
2026-11-18 19:45. The flight team saw that the wind had moved the balloon 9 kilometers from its planned place. It suspected the wind and asked for a second balloon, which needs one day.
2026-11-18 20:35. The network team compared the recordings and found tunnel errors with the address of the core gateway and the hardware address of the measuring server.
2026-11-18 20:52. The company took the measuring server off the network and did not switch it off.
2026-11-18 21:00. No failure came, and none came later. The balloon was still 9 kilometers from its planned place.
2026-11-18 21:30. The mobile operator read the counter of its core gateway. The core gateway had sent no tunnel error (Error Indication) on that evening.

What the false messages changed. Each false message named one tunnel. The base station deleted the record of this tunnel. The security gateway had encrypted the false messages together with the true ones, because they came from the clear side.

What is known about the adversary. The identity and the purpose are not known. The session at 17:52:40 is not explained: the maker of the measuring server can use this relay for support, but it says that none of its people had a session on that evening. This session is the most probable way in. It is not proved. The company does not know how the session was possible, and the maker has other customers with the same server.

Other explanations that were examined.
The wind and the backhaul radio link. The recording in the ground station has every packet that the balloon sent. For the way up, the base station counted no lost packet between 17:00 and 22:00. The report excludes this cause.
The radio link between the balloon and the phones. The base station measured the same signal from the phones before, during and after the failures. All phones failed in the same half second. The report excludes this cause.
A restart or a fault of the core gateway. It answered each question of the base station, it continued to use the tunnels after the errors, and its counter shows that it sent no error. The report excludes this cause.
A fault of the measuring server. The maker says that the software of this server has no function that sends tunnel messages. The report excludes this cause.
A mistake or a test of a colleague. No work and no test was planned on that evening, and nobody was in the locked room between 16:00 and 20:50. The report excludes this cause.

Lessons and decisions of the company. Since 2026-11-19 the support connection of the measuring server is closed, and it opens only when a person of Corrieshaw opens it. Since 2026-11-19 the switch accepts the internet address of the core gateway only from the port of the station router, and the measuring server cannot reach the security gateway. A device that takes the place of the router can still send this message. The network team owns this risk. Design and Engineering and the mobile operator change the next balloon: the base station then accepts a tunnel message only through an encrypted tunnel that ends at the core gateway itself. This closes the risk. Security Operations owns the open question about the session at 17:52:40, and the answer of the maker closes it.
