TLP:CLEAR
Fennimoor Deep Space, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC. This text describes the company before 2026-12-12.

Fennimoor Deep Space operates large antennas that speak with spacecraft beyond the Moon. The data of the missions goes into the mission archive. Partners, for example a university, may read a part of it.

Places. The antennas, the mission network and the laboratory are on land, at one site. The spacecraft are in deep space and are not a part of this description.

Mission network (203.0.113.x). The partner gateway (203.0.113.10) is the only way for a partner into the mission network. The partner gateway can be reached only from the network of the university and from the laboratory. A partner logs in with SSH, with an account and a secret. The gateway then opens its own second session to the mission archive (203.0.113.50). So the archive sees the address of the gateway and not the address of the visitor. The log server (203.0.113.60) receives the records of the gateway and of the archive by syslog.

Mission archive files. The archive has weather data of the antennas, schedules and navigation files. A navigation file says where a spacecraft is and where it goes.

Partner account. The account partner-07 belongs to a university that is a partner of many years. Two people of the university have its secret. The university works from the address 198.51.100.20. It needs weather data and schedules. The account can also read the navigation files, because the gateway makes no difference between the files. The gateway does not check if the address of a login belongs to the partner.

Laboratory. Engineers test receivers in the laboratory, room L-12. Its network has the addresses 192.0.2.x. The laboratory can reach the partner gateway and the internet. The computers of the laboratory are not described here. They are in a separate file, the inventory.

Links. The connections of the partners go from their own network to the partner gateway. No radio link is a part of this description.

Services. The partner access service lets partners read files of the mission archive through the partner gateway. The archive service keeps the files. The antenna service speaks with the spacecraft and is separate. The laboratory test service tests the receivers and the cables of the antennas, with computers in the laboratory.

Records. The gateway writes a record of each login and logout, with the account, the address and the number of the session. The archive writes a record of each file that is read, with the name, the size, the account and the number of the session. The archive does not write the address of the visitor. Nobody compares the two records. A recording of the packets of the laboratory network is kept for a short time only, and nobody looks at it. The switch of the laboratory writes down when it sees a hardware address for the first time. Nobody compares this record with the inventory.

Teams. Security Operations operates the accounts, the gateway and the logs. The head of operations decides about the antennas and the archive. The engineers of the laboratory connect their own test equipment. The Mission Lead decides for the company.

If the partner access is closed. Security Operations can close an account, end a session, or switch the gateway off. Then partners cannot read files. The antennas and the spacecraft do not need the gateway.

Duties. Security Operations starts the clock with the alarm. A partner whose account was misused is told on the same day.
