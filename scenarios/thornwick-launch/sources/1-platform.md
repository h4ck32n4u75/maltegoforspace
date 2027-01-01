TLP:CLEAR
Thornwick Launch, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC.

Thornwick Launch starts small rockets from one launch site. The rocket of this campaign is THORNWICK LARK. The launch site has one pad, a launch control room and a range. The range is the part of the site that follows the rocket and protects the public.

Places. The launch site is on land at the coast of Portugal, at latitude 38.0 and longitude -8.8. The company Pellworth Timing Service, hypothetical, maintains the time equipment from its office on land in Portugal, at latitude 39.6 and longitude -8.4. The GPS satellites are in medium Earth orbit. Thornwick Launch does not operate the GPS satellites. It uses their signals.

Launch complex. The rocket stands on the pad. The countdown software runs in the launch control room. The countdown clock hangs on the wall of the launch control room and is not connected to a network.

Range. The telemetry receiver (192.0.2.10) receives the radio signal of the rocket and sends the data over the range network to the range display server, in the packet format of IRIG 106, in UDP to port 6000. Each message has a sequence number. Once each second the receiver sends a packet that holds only the time and the source of that time. The range display server (192.0.2.20) runs the telemetry display software for the range safety officer. The packet recorder (192.0.2.30) is on the same network and records its traffic. The time server (192.0.2.5) gives the time to the range display server.

Clocks. GPS clock A has its own antenna. It gives its time as an IRIG-B signal by cable to the telemetry receiver, the packet recorder and the countdown clock. The time server has a second GPS receiver with its own antenna, called clock B. The range display server has no cable from clock A. It asks the time server for the time over the network with NTP, one question every 64 seconds, and it shows its own time in each question. A second time server is away for calibration and was not replaced, so the range display server has one source of time. Its time program accepts a very different time only when 900 seconds have passed since the last time that it accepted.

Time source setting. The time server has a web page for its maintenance. The time source setting on this page has the value GPS or the value manual with an offset in seconds. When the value is GPS, the time server gives the time of its GPS receiver, and each NTP answer has the reference ID GPS. When the value is manual, the time server uses its own internal clock with the offset, and each NTP answer has the reference ID LOCL. The page is on the maintenance network, on the second port of the time server (198.51.100.5). A login with a user name and a password can change the setting. A second person is not needed.

Age of the telemetry. Once each second, the telemetry display software subtracts the time in the newest time packet from the time of the range display server. The result is the age of the telemetry. The limit is 1.00 second. Above this limit, the display shows "TELEMETRY STALE", and the countdown software holds the countdown by itself. A person must release the hold.

Links. The rocket sends its telemetry over a radio link to the telemetry receiver. The GPS signals arrive at the antennas of clock A and clock B in L-band. The remote maintenance connection goes from the office of Pellworth Timing Service over the internet to the remote maintenance gateway (198.51.100.60 on the maintenance network).

Services. The countdown service runs the countdown and its holds. The range timing service gives the time to the equipment of the range. The range safety monitoring service shows the state of the rocket to the range safety officer. The vehicle telemetry service carries the data of the rocket from the radio signal to the display. The remote maintenance service lets the maintenance company work on the equipment from a distance.

Flight safety system. The equipment that ends a dangerous flight is separate. It has no connection to the range network or to the maintenance network.

Records. The packet recorder keeps the traffic of the range network for 72 hours. The program Zeek on the packet recorder writes one record for each NTP message, with the time, the two addresses, the mode, the stratum, the reference ID and the transmit time. The remote maintenance gateway writes a record of each session, with the start, the end, the account and the source address. The time server writes a record of each change of a setting, with the time, the account, the old value and the new value. The telemetry receiver writes its signal strength and each lost frame. Security Operations owns the records of Zeek and of the gateway. Design and Engineering owns the record of the time server.

Teams. The launch director decides about the launch. The range safety officer decides if the range is safe and if a display can be trusted. The launch team runs the countdown and the range equipment. In the response procedures, the launch team has the role Satellite Operations. Security Operations operates the accounts, the maintenance gateway and the logs. The Mission Lead decides for the company. Design and Engineering designs the range network and keeps a protected copy of the settings of the time server.

If the time server gives a wrong time. The launch team holds the countdown. The range display server keeps its correct time until 900 seconds have passed since the last time that it accepted. If the launch team sets the source back to GPS before that, the clock of the display does not move. If the clock has moved, nobody changes it before Security Operations has copied the records.

If the time of the range display server is not reliable. The launch team keeps the countdown on hold. The countdown clock and the packet recorder continue with clock A. After Security Operations agrees, the launch team can restart the time program of the range display server. The program then takes the time of the time server at once, and the display is not available for two minutes.

Launch day rules. From the start of the countdown to its end, all changes of equipment are frozen. A work order is needed for each exception.

Duties. Thornwick Launch has its seat in Portugal and is in the scope of the NIS2 directive. Security Operations starts the clock when the company becomes aware of a significant incident: an early warning within 24 hours, an incident notification within 72 hours and a final report within one month. The Mission Lead approves each text before it is sent.
