TLP:CLEAR
Calderbeck Satellite Networks, incident report of 2026-11-18. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. An unknown adversary logged in to terminal 17 with the backup account from the address of terminal 42. With the maintenance access that is stored in terminal 17, the adversary copied three files from the file server of the pumping station and sent them to the address of terminal 42.

Timeline.
In the days before 2026-11-18. Fellmere Water complained that the pumping station had used about three times its normal data in each of three nights. It asked if the terminal is broken. The night of 2026-11-18 was the fourth.
2026-11-18 00:00 to 24:00. The hub recorded all traffic of terminal 17.
2026-11-18 01:58:05 to 01:59:56. Terminal 17 refused nine logins from 198.51.100.42, with the accounts admin, operator, service and backup.
2026-11-18 02:02:35. Terminal 17 accepted a login with the account backup from 198.51.100.42.
2026-11-18 02:02:42 to 02:04:24. Three files went from the file server to terminal 17, and from there to 198.51.100.42: pump-drawings.zip (352000 bytes), maintenance-plan.pdf (338000 bytes) and site-photos.zip (346000 bytes).
2026-11-18 02:04:30. The account backup logged out.
2026-11-18 09:30. A technician logged in to terminal 17 from the management network. The visit was in the work plan.

What is known about the adversary. The identity and the purpose are not known. The adversary had the correct password of the account backup. It is not known how the adversary got it. The address 198.51.100.42 belongs to terminal 42. It is not known who used it, or how the site of terminal 42 was entered.

Other explanations that were examined.
A weak signal. The terminal reported a signal quality from 9.3 to 9.5 decibels in all 144 measurements of the day. This is the direction from the hub to the terminal. For the other direction, the recording at the hub has no gap. The report excludes this cause.
Repeated data. TCP repeated two packets in the whole day, both from the pump station computer and none in the night. The report excludes this cause.
A restart or a fault of the terminal. The time since the start grew without a jump. The report excludes this cause.
A technician. The work plan has no visit in the night, and the login did not come from the management network. The report excludes this cause.

What was not examined. Only the fourth night was recorded. The other terminals were not checked for the account backup. The customer has not answered the question about the login record of the file server.

Lessons and decisions of the company. The account backup is removed from every terminal. The terminals accept a login only from the management network. The stored password for the file server is deleted from terminal 17. On the request of Calderbeck, Fellmere Water closes the maintenance access on its file server. The customer at terminal 42 is informed, because its network can be entered too.
