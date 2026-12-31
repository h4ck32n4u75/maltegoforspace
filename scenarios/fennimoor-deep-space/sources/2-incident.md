TLP:CLEAR
Fennimoor Deep Space, incident report of 2026-12-18. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. In the night of 2026-12-12 an unknown adversary read 14 navigation files of the mission archive with the account of a partner. The files were taken. The session did not come from the partner. It came from a small computer in the laboratory of the company that was in no list. After that, the same amount of data went from this computer to an address on the internet. No spacecraft and no antenna was touched.

Message of the archive on the morning of 2026-12-12: ARCHIVE REPORT, 2026-12-12. ACCOUNT partner-07. 14 FILES, orbiter-navigation-01 TO 14. FIRST FILE 01:14 UTC.

Timeline.
2026-03-17 10:22:41. The switch of the laboratory saw the hardware address 02:00:00:00:10:4d for the first time, on port 14. An engineer had connected a small computer to test cables for two days. It stayed there, it was never registered, and nobody gave it updates.
2026-12-11 14:02:10. The partner logged in from 198.51.100.20 and read two files, weather data and a schedule. This was normal work.
2026-12-11 19:20:31. The partner logged in from the same address and worked in session 3311. This was normal work. The details are not described here: they are the exercise in the README.
2026-12-11 22:00:10. The small computer asked for its address again. It has the name bench-tester and the address 192.0.2.77.
2026-12-12 00:31:00. The address 198.51.100.199 on the internet sent a message to the small computer. This connection was open before the recording began.
2026-12-12 00:36:20. The small computer asked for 30 addresses of the laboratory, one after the other.
2026-12-12 01:12:04. The small computer opened a session to the partner gateway, and the account partner-07 logged in from 192.0.2.77, session 3312.
2026-12-12 01:14:00. The session read the first navigation file. It read 14 files with 1,385,300 bytes.
2026-12-12 01:27:43. The session ended.
2026-12-12 01:36:00. The small computer began to send data to 198.51.100.199. The amount was the same as the amount that it had received from the gateway.
2026-12-12 08:10. Security Operations read the message of the archive. The head of operations suspected the partner.
2026-12-12 08:40. Security Operations closed the account partner-07 and compared the session of the night with the two sessions of the day.
2026-12-12 09:05. Security Operations searched for all computers in the laboratory network, with permission. Nine devices answered. Eight of them are in the inventory. The ninth, 192.0.2.77, is in no list. The ninth computer of the inventory is the laptop that asked.
2026-12-12 09:30. Security Operations blocked port 14. A specialist saved the memory and the disk of the small computer before it was switched off.
2026-12-12 10:15. The company called the university. Nobody of the university was in the laboratory, and no script of the university runs at night. The university helped and checked its own computers.

What is known about the adversary. The identity and the purpose are not known. It is not known how the adversary got into the small computer, how the adversary got the secret of the account, and which of the two came first. The orders probably came through the address 198.51.100.199: two times it sent a message, and the small computer acted less than a minute later. The address is not a name. It can belong to another victim. The gateway cannot be reached from the internet, so the adversary needed a computer in the network of the university or in the laboratory. This adversary used the one in the laboratory.

Differences between the day and the night. In the day, the client was OpenSSH 9.6 from the address of the university. In the night, the client was paramiko 3.4.0 from the laboratory. The account was the same.

Other explanations that were examined.
The partner took the files. The address, the program and the fingerprint of the program are different from the two visits of the day. The packets do not support this explanation.
An engineer of the laboratory took the files. The engineer who connected the small computer did not use it after March. The times of the messages from the internet fit orders from outside. The packets do not prove it.
A changed hardware address. In the recording of the mission network, the session has the hardware address of the router. This is normal behind a router.

Limits. The SSH sessions and the connection to the internet are encrypted. The company compared amounts and times, and not contents. The switch writes down only the first time that it sees an address. It does not show that the computer was there on each day.

Lessons and decisions of the company. The university has a new secret since 2026-12-14. Since 2026-12-14 the gateway lets each partner reach only the partner's own files. Since 2026-12-18 only a registered computer gets a connection in the laboratory. A list of hardware addresses is a first step, because a hardware address can be copied. Security Operations owns this risk. Each partner tells the company the addresses that it uses. Since 2026-12-18 a rule gives an alarm when a partner account reads a file and the login of the same session did not come from an address of this partner. The rule does not see an adversary at the partner's own computer. Security Operations tests the eight devices that answered the small computer in the night, and checks that the files in the archive were not changed. Each week, Security Operations compares the laboratory network with the inventory, and each device has a person as its owner.
