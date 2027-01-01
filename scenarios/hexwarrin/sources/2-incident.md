TLP:CLEAR
Hexwarrin Imaging, incident report of 2026-12-29. SYNTHETIC: a hypothetical incident for training. No fact here is real, and the storm in this report is invented too. All times are UTC.

Summary. An unknown adversary sent a false collision warning to the warning intake, with the correct key of the supplier. The planning software believed it and commanded a burn. HEXWARRIN-2 moved without a true reason. The adversary put a false message among the collision warnings, and nothing else was touched. The satellite was not damaged.

Timeline.
2026-12-28 22:40:07. A warning arrived at the intake: HEXWARRIN-2 and OBJECT 90012, distance 84 meters, probability of collision about 1 in 120, closest approach 2026-12-29 at 02:44:10. Its number is MRF-2026-031977. The key was correct. The address of the sender was 198.51.100.140.
2026-12-28 22:40:08. The planning software planned a burn. No person was asked, because it was outside of office hours.
2026-12-28 23:26. The evening pass of HEXWARRIN-2 began.
2026-12-28 23:31:20. The planning software sent the command to the satellite through the ground station.
2026-12-28 23:50:00. The satellite fired its thruster for 10 seconds, forward. The change of speed was 0.10 meters per second.
2026-12-29 08:10:01. The first signal of the satellite came 1.2 seconds later than predicted. The mean height was about 185 meters higher than in the evening.
2026-12-29 09:30. The flight team saw that no second warning had come. It thought of the storm of the night and closed the case.
2026-12-29 10:15. The flight team called the supplier to say thank you. The supplier answered that it had sent no warning for HEXWARRIN-2.
2026-12-29 10:40. Security Operations found the address 198.51.100.140 in the intake log.
2026-12-29 11:00. The company switched off the automatic burn, and a person read each warning. At 13:20 the key was changed.

The two orbits, as two lines each, calculated from measurements until 2026-12-27 at 12:00. The first pair is HEXWARRIN-2, before the burn. The second pair is OBJECT 90012. Both are training data.
1 90011U 26900A   26361.50000000  .00000000  00000-0  00000-0 0  9991
2 90011  97.9000  20.0000 0010000  90.0000   0.0000 14.82958855    16
1 90012U 26900A   26361.50000000  .00000000  00000-0  00000-0 0  9992
2 90012  82.5000 140.0000 0020000  60.0000  60.0000 14.81053728    18

What is known about the adversary. The identity and the purpose are not known. It is not known how the adversary got the key. The address 198.51.100.140 belongs neither to the supplier nor to Hexwarrin.

Other explanations that were examined.
Space weather. In this exercise a geomagnetic storm of level G2 occurred in the night of 2026-12-28. A storm can only make the drag of the air stronger, and drag brings a satellite down. HEXWARRIN-2 was higher. The thruster ran because of a command. The report excludes this cause.
The object. OBJECT 90012 is real in this exercise. It has no engine, and its orbit did not change. Its owner did nothing. At 02:44:10 it was about 4,980 kilometers away from HEXWARRIN-2. The report excludes this cause.
A person at mission control. No stranger was logged in at mission control on that evening. The ground station sent no other command in the whole night. The report excludes this cause.
A fault of the planning software. The software followed its rule: the probability in the warning was above the limit. The report excludes this cause.
A mistake or a test of the supplier or of a colleague. The number MRF-2026-031977 is not in the list of the messages that the supplier sent. The address is not an address of the supplier. Only the supplier and the intake had the key. Nobody in the two companies had a test on that evening. The report excludes this cause.

Lessons and decisions of the company. Since 2026-12-29 the key is new, the intake accepts it only from the address of the supplier, and a person must approve each burn, also at night. The list of addresses has an owner, Security Operations. Design and Engineering changes the next version of the planning software: no warning can start a burn alone. The intake asks the supplier for the same warning a second time, on a connection that Hexwarrin opens itself, and the software compares the warning with the orbit data of Hexwarrin. If the supplier itself is attacked, both messages can be false. The flight team owns this risk, and a second source of warnings at all hours closes it. It is not known if the new key is safe, because nobody knows how the old one was lost. Security Operations owns this risk, and the answer to this question closes it.
