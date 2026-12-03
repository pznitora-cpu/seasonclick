# Four Seasons — Anywhere QR / Multi-player Shared Screen

## Architecture
- Public HTTPS website + WebSocket relay is deployed on a public host.
- Any number of phones can scan the same QR and open the site from any internet connection.
- A small `td_bridge.py` process runs on the TouchDesigner computer and makes an OUTBOUND secure WebSocket connection to the public relay.
- Every player controls ONE shared TouchDesigner output. The latest button press wins.

## A. Deploy the public website (Render example)
1. Create a Git repository and upload the contents of this folder.
2. Create a new Web Service on Render from that repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn server:app --host 0.0.0.0 --port $PORT`
5. Add environment variables:
   - `PUBLIC_URL` = the final public URL, e.g. `https://your-service.onrender.com`
   - `TD_TOKEN` = a long random secret. Keep it private.
6. Deploy. Open `https://your-service.onrender.com` to check the site.
7. QR image: `https://your-service.onrender.com/qr.png` (can be printed and placed at the installation).

`render.yaml` is included as a deployment reference. Configure the environment variables in the host dashboard.

## B. Run the TouchDesigner bridge on the TD computer
Install Python dependencies:
```bash
pip install websockets python-osc
```
Set the same `PUBLIC_URL` and `TD_TOKEN` that you configured on the host.

Windows PowerShell:
```powershell
$env:PUBLIC_URL="https://your-service.onrender.com"
$env:TD_TOKEN="paste-the-same-secret-here"
python td_bridge.py
```
macOS/Linux:
```bash
export PUBLIC_URL="https://your-service.onrender.com"
export TD_TOKEN="paste-the-same-secret-here"
python3 td_bridge.py
```
The bridge must remain running while the interactive installation is in use. It connects OUTBOUND, so you do not need to expose your local computer or OSC port to the public internet.

## C. TouchDesigner OSC setup
1. Add OSC In CHOP or OSC In DAT.
2. Set Network Port to `9000`; enable Active.
3. Connect the received addresses to your existing scene-switching logic:
   - `/season` : String (`Spring`, `Summer`, `Autumn`, `Winter`)
   - `/season/index` : Integer (`Spring=0`, `Summer=1`, `Autumn=2`, `Winter=3`)
   - `/all` : Integer `1`
4. The bridge defaults to sending OSC to `127.0.0.1:9000`. If TD is on another machine, set `TD_OSC_HOST` to its LAN IP.

## D. QR usage
Print or display the QR image at `/qr.png`. Users scan it with their phone camera. The URL must be the public HTTPS URL; the QR is not tied to a local Wi-Fi network.

## Behavior and limitations
- Multi-player means multiple phones can connect simultaneously.
- All phones control one shared screen, not separate visuals per phone.
- Last press wins if two players select different seasons close together.
- Current season and online-player count are relayed to connected browsers.
- This simple relay stores state in process memory. Use one server instance (one replica) for this setup; horizontal scaling requires Redis/pub-sub shared state.
- For public exhibition, use a strong random `TD_TOKEN`, HTTPS hosting, and keep the token only on the TD computer and hosting environment.
- Free hosting may sleep after inactivity or have WebSocket/session limits; use a paid always-on host for a reliable public installation.
- The `.toe` project itself is not automatically modified. Patch the OSC In output into your existing TouchDesigner network.
