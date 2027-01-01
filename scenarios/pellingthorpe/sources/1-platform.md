TLP:CLEAR
Pellingthorpe Marine, platform description. SYNTHETIC: a hypothetical company for training. No fact here is real. All times are UTC.

Pellingthorpe Marine operates one supply ship, MV Example Teal, from an office on land.

Places. The ship works at sea. The office, and the station of the satellite provider, are on land. The satellite and the station belong to the provider and are not in scope.

Link. The ship has a satellite antenna, a Very Small Aperture Terminal (VSAT). The gateway is the device through which everything on the ship goes in and out. The signal from the satellite to the ship is the downlink. It covers a very large area, and each antenna in this area receives it. The direction from the ship to the satellite is a narrow beam. The provider does not encrypt the downlink. It uses DVB-S2 with the Generic Stream Encapsulation (GSE), which cuts a long packet into fragments.

On the ship. The email computer (192.0.2.15) collects and sends the email of the ship. The bridge computer (192.0.2.31) asks for the weather three times a day, with TLS.

At the office. The mail server mail.pellingthorpe.example has the address 198.51.100.10.

Services. The ship email service carries the email of the ship from and to the office. The email program collects email with POP3 on port 110 and sends it with SMTP on port 25, both without TLS. It was set up in this way on its first day.

Papers. The office sends crew lists, cargo lists and port plans to the ship as plain text in an email. The ship sends noon reports and orders to the office.

Records. The gateway keeps a record of each connection. The provider makes a recording of the frames at its station only when a customer asks for it. Nobody searches public websites for papers of the ship.

Teams. The Mission Lead decides for the company. Satellite Operations operates the gateway and speaks with the provider. Security Operations operates the accounts and the email.
