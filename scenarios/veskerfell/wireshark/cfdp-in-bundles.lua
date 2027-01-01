-- Tells Wireshark that service 1 of a bundle is CFDP. IANA, "ipn" Scheme URI Well-Known Service Numbers for BPv7: 1 = CCSDS File Delivery Service.
DissectorTable.get("bpv7.payload.ipn_serv"):add(1, Dissector.get("cfdp"))
