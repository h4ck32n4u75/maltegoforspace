TLP:CLEAR
Harrowmere Shipping, incident report of 2026-12-22. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. An unknown adversary controlled the voyage planning computer of the ship HARROWMERE TERN through the satellite link. The adversary used it to send false position data on the navigation network with the source identification of receiver 1. The autopilot followed the false position, and the ship went 926 metres (0.5 nautical miles) to the south of its planned track before an alert came. Nobody was hurt and the ship was not damaged.

Timeline.
2026-12-19 09:12. The chart update program of the voyage planning computer installed a package from an e-mail attachment. The e-mail said that it was an urgent chart correction. The package did not come from updates.harrowmere.example. The program showed a warning that the signature was not valid, and it permitted the installation.
2026-12-19 09:20. The voyage planning computer made its first connection to the server chart-notices.example, address 203.0.113.77, port 443. From then on it connected to this server every five minutes. This server had not been contacted before that day.
2026-12-22 03:55. One of these connections brought about 44 kilobytes to the ship. Each other connection to this server in the capture brought less than 2 kilobytes. The content is encrypted and is not known.
2026-12-22 03:58:52. The voyage planning computer joined the multicast group of the navigation data. It had not joined this group before in the capture of 72 hours.
2026-12-22 04:00:00. The voyage planning computer (192.0.2.50) began to send position and course sentences with the source identification GP0001. Each one had the line count of the sentence that receiver 1 had sent about 35 milliseconds before. Receiver 1 (192.0.2.11) continued to send its own data.
2026-12-22 04:00 to 04:31. The false position stayed on the planned track. The autopilot steered 4.6 degrees to the right to hold it there, and the ship moved to the south by up to 0.5 metres each second. The false course said 90 degrees and the gyrocompass said 94.6 degrees.
2026-12-22 04:31:52. The electronic chart system gave an alert: the difference between receiver 1 and receiver 2 was more than the limit of 0.5 nautical miles.
2026-12-22 04:34. The officer of the watch compared the depth and the radar with the chart. The echo sounder showed 112 metres and the chart showed 142 metres at the displayed position. The officer changed to steering by hand, and called the Master.
2026-12-22 04:41. The officer selected receiver 2 as the position source. The position then agreed with radar and depth. The Master reported suspected GPS spoofing to Fleet Operations.
2026-12-22 05:10. Fleet Operations asked Security Operations if the cause was in a system of the company. Security Operations found the connections to chart-notices.example in the firewall log, and the package in the log of installed programs.
2026-12-22 05:26. The ship disconnected the voyage planning computer from both networks at the request of Security Operations. The false sentences stopped at the same moment.
2026-12-22 05:40. The ship was again on its planned track.
2026-12-22 11:30. Security Operations received the two packet captures from the ship and confirmed the source of the false data.

What is known about the adversary. The identity and the purpose are not known. The adversary knew the format of the navigation network, the source identification of the selected receiver and its line count. It is not known how the adversary chose this ship.

Other explanations that were examined.
False signals from outside, GPS spoofing. False satellite signals would change the position that a receiver calculates. Receiver 1 and receiver 2 continued to calculate the true position, and they agreed with each other, with the gyrocompass, with the speed log and with the depth. The signal strength of the nine satellites did not change at 04:00. The report excludes spoofing by radio.
GPS jamming. Both receivers kept a position with nine satellites for the full time. The report excludes jamming.
A fault of receiver 1. Receiver 1 sent correct data for the full time.
Wind and current. The officer of the watch first thought that a current was the reason for the heading of 94.6 degrees. The position of receiver 2 showed that the ship really moved to the south, so no current had to be corrected.
Space weather. In this exercise no geomagnetic storm occurred in the 24 hours before the incident.

Lessons and decisions of the company. Since 2026-12-22 the chart update program refuses a package without a valid signature, and the firewall permits the voyage planning computer to connect only to updates.harrowmere.example. Since 2026-12-23 the voyage planning computer has no connection to the navigation network, and the officer moves each route by hand with a checked storage device. Since 2026-12-23 the officer of the watch compares the two receivers every 15 minutes, and the alert limit between them is 0.1 nautical miles. These are procedures and settings, and the electronic chart system still accepts data by its source identification only. Design and Engineering adds a gateway between the two networks to the next dry dock of the ship. The gateway permits only the route from the voyage planning computer, and it refuses each datagram that has a source identification from an address that is not registered for it. The network recorder then sends an alert record to Elastic for each refused datagram.
