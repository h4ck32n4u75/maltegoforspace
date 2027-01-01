TLP:CLEAR
Thornwick Launch, incident report of 2026-12-28. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. An unknown adversary used the maintenance account maint2 through the remote maintenance gateway and changed the time source setting of the time server from GPS to manual, with an offset of plus 2.5 seconds. The range display server later took this time. Good telemetry then looked too old, and the countdown held by itself. Nobody was hurt, and nothing was damaged. The rocket did not leave the pad, and the launch moved to another day. The flight safety system was not touched.

Timeline.
2026-12-28 09:40:50. The remote maintenance gateway opened a session for the account maint2 from the internet address 203.0.113.145. The gateway was still connected, because its closing was not on the checklist of the countdown.
2026-12-28 09:41:12. The account maint2 logged in to the web page of the time server from the gateway. The page showed the source GPS, the offset 0.000 seconds, and the GPS receiver locked to 9 satellites.
2026-12-28 09:41:20. The account maint2 changed the time source setting from GPS, offset 0.000 seconds, to manual, offset plus 2.500 seconds. The change record of the time server and the recording of the maintenance network show the same change.
2026-12-28 09:56:33. The clock of the range display server moved 2.5 seconds ahead.
2026-12-28 09:56:34. The display showed "TELEMETRY STALE, 2.54 s, limit 1.00 s", and the countdown held by itself. The planned liftoff was 10:10:00.
2026-12-28 09:58. The launch team suspected the radio link of the rocket, and later the range network.
2026-12-28 10:06. The launch director asked Security Operations if the cause was in a system of the company.
2026-12-28 10:24. Security Operations found the change of the setting, blocked the account maint2 and disconnected the remote maintenance gateway.
2026-12-28 10:31. Security Operations copied the records of the time server and of the gateway.
2026-12-28 10:50. The launch window closed. The launch director moved the launch to another day.
2026-12-28 11:15. The launch team set the time source setting to GPS again and restarted the time program of the range display server. The range safety officer compared the display with the countdown clock and released the display for use.

What is known about the adversary. The identity and the purpose are not known. The adversary had a valid password of the account maint2. It is not known how the adversary got it. The packets show the address of the gateway and not the person behind it. No malicious software was found on the gateway, the time server or the range display server.

Other explanations that were examined.
A fault of the radio link. From 09:39 to 09:58 the telemetry receiver recorded a strong signal and no lost frame. The report excludes this cause.
A slow or damaged range network. No message of the telemetry receiver is missing in the recording, and the time packets arrived without a delay that comes near the limit. The report excludes this cause.
A slow range display server. From 09:39 to 09:58 the processor load of the range display server was at most 12 percent, and its receive queue was empty. The report excludes this cause.
GPS jamming, false GPS signals or a broken antenna. GPS clock A and the GPS receiver of the time server stayed locked for the full morning, and the receiver of the time server had 9 satellites before and after the change. The time server stopped using GPS because of the command. The report excludes these causes.
An error of clock A. The countdown clock gets its time from clock A. It was correct for the full morning: the range safety officer compared it with an independent time signal at 09:30 and at 10:40. The report excludes this cause.
A leap second. No leap second was announced for the end of December 2026, and the change was 2.5 seconds. The report excludes this cause.
A mistake of a colleague. The address 203.0.113.145 does not belong to Pellworth Timing Service or to Thornwick Launch. The owner of the account maint2 was in the launch control room of Thornwick Launch from 08:30 to 11:00, with witnesses, and had no session open. Three people of Pellworth Timing Service can use the gateway. Thornwick Launch asked all three, and none of them was working on this system. All changes were frozen for launch day, and no work order existed. The report excludes a mistake.

Lessons and decisions of the company. The hold was the correct result, and the limit of 1.00 second stays. Since 2026-12-29 the remote maintenance gateway is switched off before each countdown starts and stays off until it ends, and the launch team checks this on the checklist. Since 2026-12-29 the launch team compares the time server with the countdown clock before each countdown. These are procedures: until the next version of the range, a person with a password can still change the time source setting before a countdown or from inside the site, and the time server does not ask for a second person. Design and Engineering changes the next version of the range. The time source setting can then be changed only at the time server itself and with a second person. The range display server gets the time of clock A by cable, so the time server alone cannot move its clock. The receiver, the recorder and the display then depend on clock A, and Design and Engineering adds an alarm for a difference between clock A and clock B. An alarm that reads only the reference ID does not see a wrong time that still has the reference ID GPS.
