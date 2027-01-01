TLP:CLEAR
Veskerfell Deep Space, incident report of 2036-05-17. SYNTHETIC: a hypothetical incident for training. No fact here is real. All times are UTC.

Summary. The probe closed and deleted file 4417, the best picture of the flyby, before the file was complete on the Earth. An unknown adversary had sent the message Finished for this file, in the name of mission control. The message came from the test network of the partner through the station node. The picture has a hole of 40,000 bytes that nobody can fill.

Timeline.
2036-05-16. It rained at the ground station. Some pieces of file 4417 and of file 4418 did not arrive. Of file 4417, the bytes 1,200,000 to 1,240,000 were missing.
2036-05-17 07:58:00. Mission control opened its session with the station node as node 10.
2036-05-17 08:04:52. A computer with the address 198.51.100.77 opened a session with the station node, also as node 10. The station node accepted it.
2036-05-17 08:05:10. This computer gave the station node one bundle for the probe: file 4417, Finished, no error, data complete. The station node sent it to the probe at once. The session ended at 08:05:12.
2036-05-17 08:12:00. Mission control asked the probe for the missing bytes of file 4417, and in the same second for the missing bytes of file 4418.
2036-05-17 09:41:39. The confirmation of the probe arrived: Finished received, file 4417.
2036-05-17 09:48:29. The missing pieces of file 4418 began to arrive. For file 4417 nothing came.
2036-05-17 10:20. The team suspected the rain and wanted to ask again.
2036-05-17 11:05. Security Operations asked the provider for the recording of the station node, and found the second session.
2036-05-17 11:40. The provider separated the test network from the station node.
2036-05-17 12:10. Mission control asked the probe for the list of the files that it holds. The answer arrived at 13:46. File 4417 was not on the list. All other files that must be there were on it.

What is known about the adversary. The identity and the purpose are not known. The adversary sent one message about one file. It is not known how the adversary knew the number of the file. The numbers rise by one, and older bundles had passed through the test network. This is an explanation and not a proof. The station node was not changed.

Other explanations that were examined.
The radio link and the rain. The rain made the first hole. On 2036-05-17 the strength of the signal was as predicted for the full time, and all other files of this day are complete. The confirmation shows that the probe had received Finished for file 4417 before the question of 08:12:00 could reach it. The report excludes the link as the cause of the missing answer.
The software of mission control, or a mistake of a colleague. The command log of mission control has no Finished for file 4417. The two people on shift say the same. The report excludes this cause.
Radiation, or a fault in the software of the probe. The recording of the station node has the message that the probe confirmed. The probe did what its rules say. The report excludes these causes.
A test of the partner. The partner had no test on 2036-05-17, and it says that the address 198.51.100.77 belongs to none of its computers. The report excludes this cause.

Lessons and decisions of the company. Since 2036-05-18 the station node accepts the name of node 10 only with a certificate. Since 2036-05-19 the probe keeps each file until a separate command deletes it. The price is memory: the probe can hold fewer new pictures. The probe still cannot check who wrote the delete command. The company asked the provider to send the session log at once and not once a day. The provider has not done this yet. Design and Engineering adds the integrity block to the next version of the flight software: the probe then accepts a message about its files only with a valid proof of mission control. Until then, the probe trusts everything that the station sends. Mission control owns this risk, and the installation of the next version closes it. Security Operations owns the open question who the adversary is, and the result of the investigation with the partner and the provider closes it.
