TLP:CLEAR
Aldermoor Earth, report of 2026-12-10 about a signal without a planned contact. SYNTHETIC: a hypothetical event for training. No fact here is real. All times are UTC. No frequency is given.

State of this report. OPEN. This is a candidate, not a confirmed threat. The report does not state that an adversary acted against the company, and it does not state what the signal was directed against.

Summary. On 2026-12-08 the command receiver of ALDER-1 had a carrier lock for four minutes, and no contact was planned. The signal did not come from the rented station Harl Point. The satellite accepted no command. A search in the older telemetry then found a lock without a planned contact on ALDER-2, on 2026-12-04. It is not known who sent the signals, from where, why, or if it was on purpose.

Timeline.
2026-12-04 20:58:40. ALDER-2 wrote the first line with a carrier lock that fits no planned contact. Nobody knew about it until 2026-12-10. The bit lock came at 21:00:00, and the last line with a carrier lock is from 21:02:00. The counter of accepted commands stayed at 78.
2026-12-05 04:16. ALDER-2 sent its stored telemetry down. Nobody compared it with the pass plan.
2026-12-08 00:41. Planned contact with ALDER-1, order 2206. The transmitter of Harl Point was on from 00:40:50 to 00:47:00. The satellite accepted three commands, and its counter went from 115 to 118.
2026-12-08 05:10:00. ALDER-1 wrote a carrier lock. No contact was planned. The level was -111 dBm.
2026-12-08 05:11:00. ALDER-1 wrote a bit lock too.
2026-12-08 05:12:00. The level reached its highest value, -103 dBm. In the planned contact, the highest value was -91 dBm.
2026-12-08 05:13:20. The bit lock was gone.
2026-12-08 05:14:00. The carrier lock was gone.
2026-12-08 12:21. ALDER-1 sent its stored telemetry down, in the planned contact of order 2207. The records of the station for this contact are not described here: they are the exercise in the README.
2026-12-10. An engineer read the telemetry of ALDER-1, found the lock and called Security Operations. Security Operations compared the telemetry with the pass plan and with the records of the station, and then searched the telemetry of ALDER-2.
2026-12-10. Security Operations asked the other operators on the same frequency and the authority for radio if one of their stations transmitted at these times. No answer had arrived when this report was written.

What the company can say. The counter of accepted commands of ALDER-1 stayed at 118 in the event, and the counter of rejected commands stayed at 3 in the full recording. No line of the telemetry is missing. The clocks of the satellite and of the station agree within 20 seconds.
The signals did not come from Harl Point. On 2026-12-08 the transmitter answered with a power of 0 watts, the antenna was parked, and ALDER-1 was below the horizon of the station at 05:12. On 2026-12-04 at 21:00:40, ALDER-2 was below the horizon of the station too.
This does not show that the network of the station is clean. It shows only that these signals did not come from its antenna.

What the company cannot say. Who sent the signals. From where. Why. If it was on purpose. If one transmitter sent both. A signal that the satellite did not recognize as a command would be in neither counter.

Explanations that are still open.
Another operator that called the wrong satellite. A similar format is possible. This is the open question of this report, and Security Operations must find the answer.
A test with a wrong setting.
A station that somebody broke into. The telemetry looks the same with a person beside a transmitter and with a person behind a computer far away.

Next steps and decisions of the company. If the answers say that no permitted station sent the signals, Security Operations looks at this candidate again. Since 2026-12-10 Security Operations compares each lock in the telemetry with the pass plan, with the time inside the telemetry, for both satellites. The same comparison runs one time over all old telemetry. Satellite Operations writes the pass plan in a form that a program can read. The company keeps the locks, the level, the counters, the pass plan and the transmitter records for the same time, for years. The next satellite must check who sent each command. ALDER-1 and ALDER-2 cannot get this check any more. The Mission Lead owns this risk.
