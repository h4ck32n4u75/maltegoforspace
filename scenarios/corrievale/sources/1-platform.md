TLP:CLEAR
Corrievale Drone Inspection, platform description. SYNTHETIC: a hypothetical company for training, simulated data. No fact here is real. All times are UTC.

Corrievale Drone Inspection takes pictures of wind turbines with one inspection drone. One pilot flies it, in view, at a height of less than 120 meters above the ground.

Places. The company works in one valley with wind turbines. Turbine 4 stands at latitude 57.2008, longitude -19.5000. The ground there is about 196 meters above the level of the sea. The valley, the turbines and the airfield are invented: on a real map, these coordinates are open water. The drone flies in the lower atmosphere, in a slow circle around the tower of the turbine, with a radius of about 40 meters. The airfield is 30 kilometers away. The drone has never flown near it. The company does not operate the airfield.

Identification. The drone sends one broadcast each second, over Wi-Fi, from one radio address (02:17:00:00:00:0a). The broadcast is a Remote ID message. It holds the serial number PRACTICE-0017-DRONE, the position of the drone and the position of the pilot. It is not signed. Everybody in radio range can receive it. In the practice recordings, its type number is 255 on purpose, and not 13 as in a real message.

Navigation. The drone has one satellite navigation receiver. It gives the position for the broadcast and for the link to the pilot. The altitude in the broadcast is measured from the smooth model of the Earth that satellite navigation uses. The altitude in the link is measured from the level of the sea. At this place, the first number is 58 meters larger. This difference is invented.

Link to the pilot. The drone and the ground station of the pilot speak MAVLink 2. Each message is signed, and it is not encrypted. The ground station refuses a message with a wrong signature. The company has the key, and the airfield does not have it.

Services. The inspection service takes the pictures. The identification service tells everybody near the drone who it is and where it is. The flight control service carries commands and values between the pilot and the drone.

Records. A receiver at the turbine records the Wi-Fi broadcasts on channel 6. It does not listen to Bluetooth. For each Remote ID message, it writes the time, the radio address, the signal strength, the serial number and the position. The ground station records the link to the pilot. The company keeps both records.

Teams. The pilot decides about the flight. The office of the company answers questions of airfields and of the authority, and keeps the list of open points.
