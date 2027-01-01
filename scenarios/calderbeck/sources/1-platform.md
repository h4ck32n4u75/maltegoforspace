TLP:CLEAR
Calderbeck Satellite Networks, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC.

Calderbeck Satellite Networks connects customers in remote places with their offices by satellite. It also looks after equipment at the sites of its customers.

Places. The hub is on land. The terminals stand on land at the sites of the customers. The satellite belongs to another company and is not in scope.

Ground segment. The hub is the central station. All traffic of the terminals goes through it. The management network of Calderbeck is 192.0.2.0/24. The monitoring station (192.0.2.10) asks each terminal every ten minutes for its values with SNMP version 2. The computer of the technicians (192.0.2.21) is used to log in to the terminals.

Link. The customer connection carries the data of a customer between its site and its office. A terminal is a satellite antenna with its equipment. The terminals have the addresses 198.51.100.0/24. Terminal 17 (198.51.100.17) stands at the pumping station of Fellmere Water. Its address inside the station is 203.0.113.1. Terminal 42 (198.51.100.42) stands at the site of another customer.

User segment. The pumping station of Fellmere Water, hypothetical, has a pump station computer (203.0.113.10), which sends a report of about 4 kilobytes to the office (203.0.113.200) every 15 minutes, day and night. It also has a file server (203.0.113.20) with drawings, maintenance plans and photos of the station.

Services. Terminal management lets technicians log in to a terminal with Telnet and change its settings. The customer connection carries the data of the customers. The station file service keeps the files of the pumping station and gives them out with FTP.

Accounts. Each technician has a personal account on the terminals. Each terminal also has an account with the name backup from the day of its installation. Nobody uses it in normal work. For the maintenance of the station, terminal 17 stores a password for the file server, for the account calderbeck-maint. The terminal has a small FTP program.

Rules. Terminals do not talk to each other. A person logs in to a terminal only from the management network. Each visit of a technician is in the work plan.

Values. SNMP gives the time since the start, the number of bytes sent, and the signal quality in tenths of a decibel. The terminal measures the signal that it receives from the hub. Below 6 decibels, the link starts to lose data.

Records. The hub keeps a record of each connection, and the Security Operations Center receives it. Each terminal writes a login log, which stays on the terminal: nobody collects it. The file server belongs to the customer. The customer has not said if the server keeps a login record.

Teams. The Mission Lead decides for the company. Satellite Operations operates the hub and the terminals and keeps the approved copy of the settings of each terminal. Security Operations operates the accounts and the logs, and speaks with the customers about incidents.
