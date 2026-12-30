TLP:CLEAR
Tarnfell Aerial Survey, incident report of 2026-12-16. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. An unknown adversary joined the Wi-Fi of the field station and sent one MAVLink message to the drone TARNFELL KITE through the radio gateway. The message used the system ID of the ground control laptop, and it changed the system ID that the autopilot listens to. The autopilot then ignored the joystick and the heartbeat of the Pilot, reported that the ground station was lost, and flew the drone back to the launch point. Nobody was hurt and the drone was not damaged. The inspection of the mast was not completed.

Timeline.
2026-12-16 09:12:04. The wireless sensor recorded 64 deauthentication frames in about two seconds, with the address of the access point as the sender. The ground control laptop lost the Wi-Fi and joined again three seconds later. The Pilot was preparing the flight and thought that the Wi-Fi signal was weak.
2026-12-16 09:31:40. An unknown device with the hardware address 02:5e:10:77:31:c4 joined the field network. Its key exchange was correct at the first attempt, so it used the right password. It got the address 192.0.2.77. This device had not been on the field network before.
2026-12-16 09:48. The drone started from the launch point beside the field station.
2026-12-16 09:59:31. The unknown device (192.0.2.77) asked the autopilot for the value of the parameter MAV_GCS_SYSID, with the system ID 255. The autopilot answered 255.
2026-12-16 09:59:50. The Pilot pushed the height stick up for four seconds beside the mast, 300 metres from the launch point. The drone climbed from 30 to 32 metres.
2026-12-16 10:00:00. The unknown device sent one message, with the system ID 255, that set MAV_GCS_SYSID to 99. The autopilot confirmed the new value.
2026-12-16 10:00:02. The Pilot pushed the height stick up again. The laptop sent the value 1700, and the drone continued to report the value 1500. The drone did not climb.
2026-12-16 10:00:05. The autopilot reported "GCS Failsafe" and started the return to launch.
2026-12-16 10:01:57. The drone landed at the launch point and stopped its motors.
2026-12-16 10:03:10. The unknown device left the field network.
2026-12-16 10:04. The Pilot reported suspected radio jamming to Flight Operations, because the ground control laptop showed that the ground station was lost.
2026-12-16 10:20. Flight Operations asked Security Operations if the cause was in a system of the company. Security Operations found the parameter change from 192.0.2.77 in the message log of the radio gateway, and the unknown device in the log of the access point.
2026-12-16 10:31. Security Operations changed the password of the field network. The Pilot connected the laptop to the radio gateway by cable.
2026-12-16 10:52. Design and Engineering read the flight log of the drone. It showed the change of MAV_GCS_SYSID from 255 to 99 at 10:00:00. The parameter was set to 255 again.
2026-12-16 11:30. Security Operations received the two packet captures from the field station and confirmed the source of the message.

What is known about the adversary. The identity and the purpose are not known. The adversary was within the range of the Wi-Fi of the field station, and knew the MAVLink format and the parameter. It is not known how the adversary got the password. The deauthentication frames at 09:12 made the laptop repeat its key exchange, and a recorded key exchange permits a person to test passwords without a connection to the network. The report does not prove that this occurred.

Other explanations that were examined.
Radio jamming. Jamming would increase the noise, and messages would be lost. The two radios measured the same signal strength and the same noise before and after 10:00:00. No message of the drone was missing in its sequence numbers, and the autopilot reported its own position each quarter of a second during the return. The report excludes jamming.
A lost Wi-Fi connection of the laptop. The heartbeat of the laptop arrived at the radio gateway each second for the full flight. The report excludes this cause.
GPS jamming or false satellite signals. The receiver kept its fix with 14 satellites, and the drone landed at the launch point. The report excludes this cause.
A fault of the autopilot. The autopilot did what its settings say. It listened to the system ID 99, and no station with this system ID sent a heartbeat.
Space weather. In this exercise no geomagnetic storm occurred in the 24 hours before the incident.

Lessons and decisions of the company. Since 2026-12-16 the field network has a new password of 24 random characters for each inspection, and the access point and the laptop accept only protected management frames. Since 2026-12-17 the laptop is connected to the radio gateway by cable during each flight, and the Pilot reads the value of MAV_GCS_SYSID before each start. These are procedures and settings, and the autopilot still accepts a parameter change from each sender that the radio gateway can hear. The company also examined the option of the autopilot that accepts messages only from the system ID in MAV_GCS_SYSID. This option does not stop this attack, because the message used that system ID. Design and Engineering adds the MAVLink signature to the next version of the drone and of the ground control laptop. The autopilot then refuses each parameter change without a valid signature. The radio gateway then checks the signature also, and it sends an alert record to Elastic for each refused message.
