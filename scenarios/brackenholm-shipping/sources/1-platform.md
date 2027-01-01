TLP:CLEAR
Brackenholm Shipping, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC.

Brackenholm Shipping operates one cargo ship, BRACKENHOLM PLOVER. The ship needs 9 meters of water.

Places. The ship operates in the open Atlantic near latitude 47.5 and longitude -14.5. The nearest land is more than 250 nautical miles away. The navigation satellites are in medium Earth orbit. Brackenholm Shipping does not operate them. It uses their signals.

Navigation signal. The satellite navigation signal arrives in the L band at the two antennas of the ship. Antenna 2 stands 24 meters behind antenna 1.

Bridge. Receiver 1 (192.0.2.11, source identification GP0001) and receiver 2 (192.0.2.12, GP0002) calculate position, height, course, speed and time from the signal, each with its own antenna. The two receivers come from different makers and have different software. They measure the strength of each satellite and write it as a full number into their sentences. The gyrocompass (192.0.2.21) gives the heading. The speed log (192.0.2.22) gives the speed through the water. The echo sounder (192.0.2.23) measures the depth below its sensor, and the sensor is 7 meters under the surface. The AIS equipment (192.0.2.24) receives the messages of other ships and sends the message of this ship. The electronic chart system (192.0.2.31) shows the position on a sea chart and gives the planned course line to the autopilot. The radar (192.0.2.32) measures the distance and the direction of the ships around. The gyrocompass, the speed log, the echo sounder and the radar do not use satellites.

Network. The equipment sends sentences of the format NMEA 0183 in UDP packets to group addresses that begin with 239. Only receiver 1 and receiver 2 send the position sentence GGA.

Services. The positioning service gives position, height, course and time to the bridge. The steering control service steers the ship so that the position on the chart stays on the planned course line. The lookout by instruments measures depth and the ships around without satellite navigation.

Records. The bridge recording keeps the sentences of the navigation network and of the radar and AIS network on the ship for 72 hours. Then it deletes them. Nobody searches it, and it is not in Elastic. The receivers do not report the noise floor at the antenna, so nobody can see it.

Alarms. The chart system gives an alarm if the ship on the chart leaves the planned course line, or if the two receivers disagree by more than 200 meters. It does not compare the position with the radar, the AIS positions or the depth.

Teams. The Mission Lead decides for the company. The Master decides on the ship. The officer of the watch steers the ship and does the lookout. In the response procedures, the officers of the ship have the role Satellite Operations. Security Operations keeps the records and writes the reports. Satellite Design and Engineering chooses and changes the equipment.

If satellite navigation is not reliable. The officer steers by hand and takes the position from radar, visual bearings and depth. Far from land and from other ships, only heading, speed and depth are left.

Duties. The company tells the maritime authority about an interference with satellite navigation within 24 hours after it becomes aware: the actual place, the date and time, and how long it lasted. The Mission Lead approves the text before it is sent.
