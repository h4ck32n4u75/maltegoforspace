# Guide 4a: Connect MISP

At the end the product can read your MISP and send a draft to it. You do this one time.

MISP is a server where teams share threat information. If you do not have MISP, go to [guide 4b](4b-find-model-share.md) and do parts 1 to 6. They do not need MISP.

## 1. Words

| Word | Meaning |
| --- | --- |
| Event | One report in MISP |
| Organisation | A team that uses this MISP |
| Taxonomy | A vocabulary that MISP uses for tags, with a definition for each tag. METEORSTORM is one of them. Guide 2 has its description |
| Auth key | A long secret text. A program uses it in place of your password |
| TLP mark | A rule for people: who may read this information |
| Distribution | A setting of the event: MISP uses it to decide who can see the event |

## 2. For the person who manages MISP

Do these on a **test server** first. The names of the buttons come from MISP 3.0.1. In a different version they can be different.

1. **Taxonomy.** Open **Event Actions**, **List Taxonomies**. Click **Update Taxonomies**. Find **meteorstorm**. It must have **version 3**, and it must be enabled.
2. **Key to read.** The user opens **My Profile**, clicks **Add authentication key**, and selects **Read only**. MISP shows the key only one time.
3. **Key to send drafts.** This is a second key, without **Read only**. Its user needs the role **User**: this role can add an event, and it cannot publish. Do not use the key of an
   administrator. Both users must be in the same organisation.
4. **Certificate.** If your MISP has its own certificate, give its fingerprint to the user. For a certificate in the file `cert.pem`:

   ```bash
   openssl x509 -in cert.pem -noout -fingerprint -sha256
   ```

## 3. Store the keys

1. Open a terminal and type:

   ```bash
   ~/.local/bin/mfs key set misp-read
   ```

2. A small window opens. Paste the key and click **Check and Save**. The window tests the key before it stores it. On a computer without a desktop, you type the key at a hidden prompt.
3. Do the same for the second key: `~/.local/bin/mfs key set misp-write`. You need it only to send a draft.

The keys are in the key store of your system. Never type a key in Maltego, in Rubani, or in a graph.

If the window says that MISP is not connected, do part 4 first, and then store the keys again.

## 4. Connect

1. Double-click the desktop icon **Maltego for Space**. Click **New**.
2. In the **Entity Palette**, search `satellite` and drag **Satellite** to the graph. The MISP actions need one entity to start from.
3. Right-click it and run **Connect to MISP**. Type the address, for example `https://localhost`. Never type a key here. Click **Ok**.

   ![Connect](img/4a-connect.png)

4. If you see a question about the certificate, compare the fingerprint in the window with the one from the person who manages MISP. Click **Yes** only if the two are the same.
5. The Output window shows "Connected to MISP", your organisation, and "This key can only read. That is correct."

## 5. Test

In a terminal, type `~/.local/bin/mfs doctor`. Look for the lines that start with **MISP** and **Key misp**. "ok" is good.

| Text | What to do |
| --- | --- |
| MISP does not answer | Is the server started? Is the address correct? |
| MISP refused the key | The key is wrong or too old. Make a new one, and store it |
| The certificate of MISP changed | Ask the person who manages MISP. If the change is correct, run **Connect to MISP** again |
| This MISP does not have the METEORSTORM taxonomy, or has a different version | The person who manages MISP does part 2, step 1 |

## Check yourself

- Why are there two keys?
- Where do you paste a key?
- What decides who can see an event: the TLP mark or the distribution?

Next: [Guide 4b: Find, model and share](4b-find-model-share.md)
