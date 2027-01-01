TLP:CLEAR
Ostlemere Orbital, incident report of 2026-12-16. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. An unknown adversary used the account svc-build of the build server and replaced the firmware update 4.2.0 for the payload controller on the transfer server. The changed file was sent to storage B of the satellite OSTLEMERE WREN. The flight software engineer found that its SHA-256 was not the value of the release record, and the activation was stopped. The changed firmware never ran. Storage A ran version 4.1.3 for the full time, and the satellite was not damaged.

Timeline.
2026-12-14 10:05:00. The build server made version 4.2.0.
2026-12-14 10:20:04. The build server (192.0.2.21) stored the file payload-controller-4.2.0.img, 98,304 bytes, on the transfer server. Two people signed the release record with the SHA-256 32b5c5301c7d7fda37210a2f4d54282b49fefab771ab6c68f1a24acc83b7395b.
2026-12-15 02:14:31. The address 192.0.2.88 stored a second file with the same name and the same size, with the account svc-build. The transfer server replaced the first file. Nobody got an alert.
2026-12-16 08:32:10. The pass started, and the transfer server started to send the file.
2026-12-16 08:35:35. The satellite asked for three missing pieces. The transfer server sent them again.
2026-12-16 08:35:44. The satellite reported that the file was complete, without an error.
2026-12-16 08:37:00. The satellite reported the SHA-256 of storage B: 476e8ca4c96f374c7b57f5ec5849e4bead6da79c9a5b8ffff49246352be8c9ff. A second report 30 seconds later had the same value.
2026-12-16 08:40. The flight software engineer found that this is not the value of the release record. The mission director stopped the activation, which was planned for 10:08.
2026-12-16 08:55. Satellite Operations suspected damage on the radio link and proposed to send the file again. The mission director asked Security Operations to examine the file first.
2026-12-16 14:30. Security Operations found the second file in the log of the transfer server and in the recording of its network. Security Operations blocked the account svc-build and disconnected the computer with the address 192.0.2.88.
2026-12-16 15:10. Security Operations copied the changed file and the log of the transfer server.

What is known about the adversary. The identity and the purpose are not known. The adversary had the access key of the account svc-build. It is not known how the adversary got it. The computer with the address 192.0.2.88 was not registered in the network of the company and had never stored a file before. It is not known if the adversary knew about the release record. Design and Engineering found that the changed file has a difference in the function that checks the authentication code of a command for the payload controller. Because the file never ran, nobody has seen its effect on the satellite.

Other explanations that were examined.
Damage on the radio link or on the private line. The file that left the transfer server on 2026-12-16 has the same SHA-256 that the satellite reported. The report excludes this cause. The three missing pieces were lost after the transfer server. It is not known if this occurred on the private line or on the radio link.
Damage in the memory of the satellite. The payload controller read storage B again for each report, and both reports have the value of the file that was sent. The report excludes this cause.
A wrong release record. The first file, stored on 2026-12-14, has the SHA-256 of the release record. The report excludes this cause.
Damage on the disk of the transfer server. The header of the file has two checksums. In the changed file, both are correct for the changed content. The report excludes this cause.
A second build. The log of the build server has only one build of version 4.2.0, and the changed file has the same build time in its header. The report excludes this cause.
A mistake of a colleague. No work order existed for that night. Four people may use the account svc-build. The company asked all four, and nobody stored a file that night. The report excludes a mistake.

Lessons and decisions of the company. Since 2026-12-17 the account svc-build has a new access key. Since 2026-12-17 a separate computer compares each update with the release record, and only then releases it for sending. This computer can read the release record and cannot write to it. The SHA-256 is compared before the upload, after the upload and once more before the activation. A new file must have a new name. These are controls on the ground: until the next version of the payload controller, the satellite accepts each complete file. Design and Engineering adds a signature to the next version. The payload controller then accepts only firmware with a valid signature, and it checks the signature with a public key. The secret key stays on the ground, and Design and Engineering must protect it and the build server. These controls do not find a change on the build server before the release, because the release record then has the SHA-256 of the changed file.
