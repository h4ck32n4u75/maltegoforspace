TLP:CLEAR
Corvane Relay, incident report of 2026-12-15. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC. No real frequency is given.

Summary. Use of channel 3 by an unknown transmitter, without permission. Two calls of a clinic did not get through, because a stronger signal was on the channel at the same time. The transponder of CORVANE-1 worked correctly and repeated both signals. Nobody commanded or damaged the satellite.

Timeline.
2026-12-15 09:05:10. The clinic, terminal T-02, called on channel 3 until 09:05:32. The clinic said that this call was good.
2026-12-15 09:12:02. A signal started on channel 3, 5.5 kilohertz above the center, 8 kilohertz wide. MON-1 measured a level of -88 dBm. It stopped at 09:12:20. No terminal has a transmit record for it.
2026-12-15 09:12:08. The clinic called until 09:12:16. MON-1 measured the clinic with -95 dBm. The call did not get through, and the clinic heard strangers.
2026-12-15 09:20:05. A signal with the same center, width and level started. It stopped at 09:20:31. No terminal has a transmit record for it.
2026-12-15 09:20:11. The clinic called again until 09:20:19. The call did not get through. The clinic told the company, and the company suspected a faulty transponder.
2026-12-15 09:31:40. The signal came again, for 30 seconds. No terminal has a transmit record for it.
2026-12-15 09:40:00. The company sent a test signal from T-90 for 10 seconds, in the center of the channel and 1 kilohertz wide. It came back with the same center and the same width.
2026-12-15 09:47:15. One more signal started on channel 3. It is not described here: it is the exercise in the README.
2026-12-15 09:58:20. The rescue team, terminal T-01, called until 09:58:41. The team said that this call was good.
2026-12-15 10:15:00. Satellite Operations moved the clinics from channel 3 to channel 4. The rescue teams moved with them, and nobody needed channel 3 after that.
2026-12-15 10:29:40. The unknown signal started again.
2026-12-15 10:30:00. Satellite Operations switched channel 3 off for one minute. The unknown signal was gone from the downlink in the same second.
2026-12-15 10:31:00. Satellite Operations switched channel 3 on. The unknown signal was there again and stopped at 10:31:25.
2026-12-15 11:10. Security Operations called each customer of channel 3. All of them answered that their terminals were silent at the times of the unknown signal.
2026-12-15 13:30. The operator of the next satellite answered that it had no transmission at this position.
2026-12-15 16:00. The company sent the report to the authority for radio, with the times, the values and the two recordings. The Mission Lead had approved it.

What is known about the adversary. Confirmed: somebody without permission used channel 3, six starts on one day, and two calls failed. The identity, the place and the purpose are not known. Security Operations keeps these open questions. The transmitter used no terminal and no account of the company. It needed only a transmitter and a place from which the satellite can be reached. It is not known if this was one person, or if this person knew that a clinic uses the channel. The signals without a record had the same center, width and level. This fits one transmitter with one setting, but it is not proved.

Other explanations that were examined.
A faulty transponder. The gain was 110 decibels in each report while channel 3 was on, and the number of faults was 0. The test signal came back as it was sent. In both failed calls, the clinic came down with the same level as in the good call at 09:05. The tests do not support this cause.
A fault of one receiver, or a radio near it. MON-1 and MON-2 are at two places and reported the same starts and stops. When channel 3 was off, the signal was gone. So the signal came through the satellite. The report excludes this cause.
A customer with a wrong setting. An approved terminal writes a transmit record also with a wrong setting. There is no such record.
A terminal that sends no record. The packets cannot exclude it. The numbers of the records have no gap, but a terminal that never reports leaves no gap. The company asked each customer, and all were silent.
A transmitter for a neighbor satellite. Its operator had no transmission at this position.

Lessons and decisions of the company. The clinics stay on channel 4 until channel 3 is quiet. After that, one channel always stays free. Since 2026-12-16 a program compares each signal on a channel with the transmit records and gives an alarm if a signal starts and no terminal has a record for the same time. It does not see an approved terminal in the wrong hands. A written plan now says who moves the clinics and how. The voice of the clinics will be encrypted when the new terminals arrive. Encryption protects the content. It does not keep the channel free. The transponder that is in orbit cannot check who sends. Satellite Design and Engineering makes this check a requirement for the next satellite. Until then, a stranger can use a channel again. The check does not stop a stronger signal on the same channel, so a call can fail also with the next satellite. The Mission Lead owns this risk.
