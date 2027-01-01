TLP:CLEAR
Veldmark Orbital, platform description. SYNTHETIC: a hypothetical company for training, simulated data. No fact here is real. All times are UTC.

Veldmark Orbital operates one Earth observation satellite from one control room.

Places. The control room and the ground station are at one site on land in Denmark, at latitude 56.0, longitude 9.0. The satellite operates in low Earth orbit.

The control program is the Veldmark Mission Console. It is an invented program and no real product. It runs on a server in the control room (192.0.2.10). Operators use it with a web browser. The computer on the desk of the operator has the address 192.0.2.31. In this exercise, the connection between the browser and the console is not encrypted.

Commands. An operator opens the command page, chooses a command, and confirms it. The console gives each command a number and sends it to the ground station. A second person is not needed.

Displays. Operators and suppliers can store a display on the console. Each operator can open a display. A display shows values of the satellite, for example temperatures. A display file can contain a script. Nobody checks a new display before an operator opens it. The console does not keep the older version of a display.

Supplier. A company makes displays for Veldmark Orbital. It has one account, supplier.display. This account can store displays from outside the company. A work order is needed for each work of the supplier, but the console does not enforce this.

Services. The command service sends commands to the satellite. The telemetry service shows the state of the satellite and sends new values to the browser each ten seconds.

Records. The console writes a log with each login, also a failed one, each logout, each display that is stored or opened, and each command, with the account and the address. It writes a fingerprint of the session, and not the session number. The web server of the console writes one record for each request, with the time, the fingerprint of the session, the method and the path. Security Operations can search the records of the web server in Elastic.

Teams. Satellite Operations operates the satellite and the console. Security Operations operates the accounts, the networks and the logs. The Mission Lead decides.
