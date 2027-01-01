TLP:CLEAR
Ostlemere Orbital, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC.

Ostlemere Orbital operates one satellite, OSTLEMERE WREN. The satellite takes pictures of the Earth for customers.

Places. The mission control center is on land in Ireland, at latitude 53.2 and longitude -7.6. The ground station is on land in Ireland, at latitude 52.1 and longitude -9.9. The satellite is in low Earth orbit, 540 kilometres above the Earth.

Satellite. The payload controller is a small computer on the satellite that runs the camera. It has two storage areas for its firmware, A and B. Storage A holds version 4.1.3, which runs now. Storage B receives an update. Nothing in storage B runs until the mission control center sends a separate activation command. After an update, the payload controller reads storage B again, calculates the SHA-256 of the content and reports it in the telemetry, two times. The payload controller accepts each complete file. It does not check a signature.

Mission control center. The build server (192.0.2.21) makes the firmware and stores the finished file in the release folder of the transfer server, with the account svc-build. This account has one access key and no second factor. The transfer server (192.0.2.30) keeps the released files and sends an update to the command front end. It accepts a second file with the same name and replaces the first one, and it gives no alert. It does not compare a file with the release record. The command front end (192.0.2.40) encrypts all data for the satellite, and it receives and decrypts the answers of the satellite. It sends the data over a private line to the ground station.

Release record. When a version is ready, two people sign a release record with the version and the SHA-256 of the file. The record is in a separate system on a separate network, which has no connection to the transfer server. Before an activation, the flight software engineer compares the SHA-256 in the telemetry with the release record. This is a step of the procedure, done by a person.

File transfer. The transfer server sends a file with CFDP in acknowledged mode, in CCSDS space packets with the APID 2045. Between the transfer server and the command front end, the packets travel in UDP to port 5000, before the encryption. The satellite asks for each missing piece, and the transfer server sends it again. The reports about a storage area have the APID 100.

Links. The command and telemetry radio link connects the ground station and the satellite. A private line connects the mission control center and the ground station.

Services. The firmware release and update service makes, keeps, sends and activates the firmware. The payload control service runs the camera. The file transfer and telemetry service carries files to the satellite and reports from the satellite. The picture service gives the pictures to the customers.

Records. The transfer server writes a log of each login and each stored file, with the time, the source address, the account, the file name, the size and the result code. The build server writes a log of each build. The release record system keeps each record with its two signatures. The mission control software keeps the telemetry of the satellite, with the reports about the storage areas. Security Operations owns the log of the transfer server. Design and Engineering owns the log of the build server and the release records. Satellite Operations owns the telemetry.

Teams. The mission director decides about each activation. The flight software engineer is responsible for the programs on the satellite and works in Design and Engineering. Satellite Operations commands the satellite and operates the ground station. Security Operations operates the accounts, the networks and the logs. The Mission Lead decides for the company.

If an update is not correct. Satellite Operations does not activate storage B. Storage A continues to run, and no function of the satellite stops. A new upload to storage B replaces the old content and needs one pass. Design and Engineering keeps a protected copy of each released file.

Duties. Ostlemere Orbital has its seat in Ireland and is in the scope of the NIS2 directive. Security Operations starts the clock when the company becomes aware of a significant incident: an early warning within 24 hours, an incident notification within 72 hours and a final report within one month. The Mission Lead approves each text before it is sent.
