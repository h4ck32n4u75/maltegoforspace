TLP:CLEAR
Kestrel Orbital, incident report of 2026-12-20. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. An unknown adversary used the account of the maintenance supplier to log in to the remote access gateway from the internet. The adversary reached the station control server and lowered the transmitter power in the pass configuration. During the next pass the satellite did not receive commands.

Timeline.
2026-12-19 22:41. The gateway accepted a login of the supplier account maint-02 from the address 198.51.100.77. This address had not been used before. The account had a password only and no second factor. The supplier states that nobody of its staff logged in.
2026-12-19 22:58. The same session opened a remote desktop connection from the gateway to the station control server.
2026-12-20 13:52. The account maint-02 changed the transmitter power in the pass configuration from 200 watts to 2 watts. No maintenance was planned.
2026-12-20 14:06. The pass of KESTREL-1 over the station began. The antenna tracked the satellite and the telemetry lock was held.
2026-12-20 14:08. Satellite Operations sent a command. No verification came. Two repeated commands had the same result.
2026-12-20 14:10. A resident reported to the local authority a parked van with a dish antenna at latitude 38.5, longitude -116.5. The authority informed the company the same day.
2026-12-20 14:15. The pass ended.
2026-12-20 14:40. Satellite Operations checked the satellite side first. The command counter had not advanced and the log of rejected commands was empty. The command receiver had no carrier lock, and its signal level stayed at the noise floor for the full pass.
2026-12-20 15:05. Satellite Operations found a forward power of 2 watts in the station record. The approved value was 200 watts. Satellite Operations then asked Security Operations if an adversary had changed the configuration.
2026-12-20 15:30. Security Operations found the change, the remote desktop connection and the login of maint-02 in Elastic.
2026-12-20 15:41. Security Operations disabled the account maint-02 and ended its session. Satellite Operations restored the approved configuration.
2026-12-21 00:49. During the next pass the satellite accepted all commands.

What is known about the adversary. The identity and the purpose are not known. The adversary had a valid password of the supplier account. It is not known how the adversary got it. The adversary knew where the station software stores the transmitter power. No malicious software was found on the gateway or on the station control server.

Other explanations that were examined.
The van. The satellite was 49 degrees above the horizon at the place of the van at 14:10, so a transmitter there could reach the satellite. The report does not show that the van transmitted. A jamming signal would raise the signal level at the command receiver. The level stayed at the noise floor. The radio monitor of the station showed no unexpected carrier near the uplink band. The company cannot confirm jamming.
An unknown object. The object with the training number 90002 stayed near KESTREL-1 from 2026-12-19, with a calculated smallest distance of about 1.2 kilometres at 3 metres per second on 2026-12-21. The owner of the object is not known. Nothing shows a hostile act of the object.
Space weather. In this exercise no geomagnetic storm occurred in the 24 hours before the pass.

Lessons and decisions of the company. Remote access gets a second factor for each account, for staff and for the supplier. The administration page of the gateway is closed to the internet. The supplier account is enabled only for a planned maintenance window. These three controls of remote access are in force since 2026-12-21. From 2026-12-21, a change of the pass configuration needs the approval of a second person, and an operator of Satellite Operations compares the active configuration with the protected copy 30 minutes before each pass. If a value is different, the operator writes down the active value, tells Security Operations and gets its agreement by telephone, and then loads the approved configuration. The station control software cannot enforce these two controls today. Satellite Design and Engineering adds them to the next version of the software: it refuses a change without a second approval, compares the configuration 30 minutes before each pass, and gives an alarm if a value is different. It does not stop a pass. Until that version is installed, a person can forget the comparison. Satellite Operations owns this risk, and the installation of the next version closes it.
