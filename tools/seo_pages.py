"""How-to pages for the C4 Raven site: one page per question people search for
(offline TAK server, federation, connecting ATAK/iTAK/WinTAK, Rocky Linux,
Docker/Podman, free TAK server options).

Every fact here comes from the CROW setup docs (c4raven-server-setup README
and docs/), the server source at the released tag, or the compare page's
sources. Keep it that way: no claim without a source, no keyword padding.

build_site.py calls topic_pages(page, esc) and adds the result to the site.
"""
import re

import self_host

BASE = "https://c4-raven.github.io"
GITHUB = "https://github.com/C4-Raven"
SETUP = f"{GITHUB}/c4raven-server-setup"
SETUP_DOCS = f"{SETUP}/blob/master/docs"
RELEASES = f"{SETUP}/releases"
SITE = "https://www.c4raven.net"
DISCORD = "https://discord.gg/CxwzMQChP3"
INSTALL_CMD = "curl -fsSL https://raw.githubusercontent.com/C4-Raven/c4raven-server-setup/master/install.sh | bash"
ROCKY_CMD = "curl -fsSL https://raw.githubusercontent.com/C4-Raven/c4raven-server-setup/master/install-rocky.sh | bash"

PORTS_TABLE = """<div class="table-wrap"><table>
<tr><th scope="col">Port</th><th scope="col">Used for</th></tr>
<tr><td>80, 443 (TCP)</td><td>Web console</td></tr>
<tr><td>8089 (TCP)</td><td>ATAK, iTAK and WinTAK devices, encrypted (TLS with a client certificate)</td></tr>
<tr><td>8443 (TCP)</td><td>Marti API (data packages, missions, plugin updates), client certificate</td></tr>
<tr><td>8446 (TCP)</td><td>Certificate enrollment</td></tr>
<tr><td>8080 (TCP)</td><td>Onboarding over a VPN or by IP address (the Connect over VPN QR code)</td></tr>
<tr><td>8554, 8322, 1935, 1936 (TCP)</td><td>Video: RTSP, RTSPS, RTMP, RTMPS</td></tr>
<tr><td>8189, 8890 (UDP)</td><td>Video: WebRTC, SRT</td></tr>
<tr><td>9100 to 9102 (TCP)</td><td>Federation Hub, only when it is installed (partners connect on 9102)</td></tr>
<tr><td>8088 (TCP)</td><td>Unencrypted devices such as some radios and gateways. Off by default: it has no encryption and no authentication</td></tr>
</table></div>"""


def _code(text):
    return f"<pre><code>{text}</code></pre>"


TOPICS = [
    # ------------------------------------------------------------------
    {
        "path": "/what-is-a-tak-server.html",
        "short": "What is a TAK server?",
        "title": "What is a TAK server? Options, needs and setup",
        "description": "A TAK server connects ATAK, iTAK and WinTAK so a team shares positions, chat, markers and files. What it does, when you need one, and the free options.",
        "h1": "What is a TAK server?",
        "answer": "A TAK server is the hub that connects TAK (Team Awareness Kit) apps such as ATAK, iTAK and WinTAK, so everyone on a team sees the same live map. Each device sends its position, markers, chat and files to the server, and the server passes them to the people who should see them. People also call it an ATAK server.",
        "body": f"""
<h2 id="what-it-does">What a TAK server does</h2>
<ul>
<li><strong>Shares the live picture:</strong> positions, markers, shapes, routes, alerts and chat, over the internet, a VPN or a local network.</li>
<li><strong>Decides who sees what:</strong> users are put in groups, and each group sees only what it should.</li>
<li><strong>Proves who is connecting:</strong> each device gets its own certificate, and the connection is encrypted with TLS.</li>
<li><strong>Stores shared files:</strong> data packages and Data Sync missions, so people who join late still get them.</li>
<li><strong>Links to other servers:</strong> <a href="/tak-server-federation.html">federation</a> shares chosen data between organisations that each run their own server.</li>
</ul>
<p>Some servers add more. CROW, for example, also carries live <a href="/guide/video.html">video</a> from drones and cameras.</p>

<h2 id="how-it-works">How a TAK server works</h2>
<p>TAK apps describe everything on the map, such as a position, a marker or an alert, as a small message called Cursor on Target (CoT). Each app sends its CoT messages to the server. The server checks which groups the sender is in and passes each message to the people allowed to see it.</p>
<p>With CROW, devices connect on port 8089 with TLS encryption, and each one proves who it is with its own certificate. Files travel separately, as data packages.</p>

<h2 id="do-you-need-one">Do you need one?</h2>
<p><strong>Not always.</strong> TAK apps on the same local network can share positions directly, with no server. You need a server when people are on mobile data or in different places, when you want user accounts and groups, when files and missions must be kept, or when you want to share with another organisation.</p>

<h2 id="options">Which TAK server to choose</h2>
<div class="table-wrap"><table>
<tr><th scope="col">Server</th><th scope="col">Best for</th><th scope="col">Runs on</th><th scope="col">Cost and licence</th></tr>
<tr><th scope="row"><a href="/">CROW</a> by C4 Raven</th><td>A server you run from a web console, with one-command or fully offline install and no TAK.gov account</td><td>Ubuntu 24.04 to 26.04, Rocky / Alma / RHEL 9, Docker or Podman (amd64)</td><td>Free, open source (GPL-3.0-or-later)</td></tr>
<tr><th scope="row"><a href="https://tak.gov/products/tak-server">TAK Server</a> by the TAK Product Center</th><td>Organisations that must run the official server, and very large deployments</td><td>Linux, with Java 17 and PostgreSQL</td><td>Free; <a href="https://github.com/TAK-Product-Center/Server">source on GitHub</a> (GPL-3.0), release packages need a TAK.gov account</td></tr>
<tr><th scope="row"><a href="https://github.com/brian7704/OpenTAKServer">OpenTAKServer</a></th><td>Raspberry Pi and other small ARM boards</td><td>Ubuntu, Raspberry Pi, Windows</td><td>Free, open source (GPL-3.0)</td></tr>
<tr><th scope="row"><a href="https://github.com/FreeTAKTeam/FreeTakServer">FreeTAKServer</a></th><td>A Python server with a REST API</td><td>Anything that runs Python 3.11</td><td>Free, open source (EPL-2.0)</td></tr>
<tr><th scope="row">Hosted services</th><td>Teams with nobody to run a server</td><td>Nothing to install</td><td><a href="https://trytak.org">TryTAK.org</a> is free for responders; <a href="https://getargustak.com/pricing">ArgusTAK</a> is free for five devices; <a href="https://takgrid.com/atak-server">TAKGRID</a> and <a href="{SITE}">C4 Raven</a> offer paid hosting</td></tr>
</table></div>
<p>More detail: <a href="/free-tak-server.html">Free and open-source TAK servers</a> and the <a href="/compare.html">feature-by-feature comparison</a>, with a source for every mark.</p>

<h2 id="what-you-need">What you need to run one</h2>
<p>For CROW, a fresh Ubuntu 24.04, 25.10 or 26.04 or Rocky / Alma / RHEL 9 machine with 4 GB of memory and 20 GB of free disk. That can be a cloud server, a virtual machine or a mini PC. A domain name is optional: without one, devices enroll by QR code over a VPN or by IP address. Other servers list their own needs.</p>

<h2 id="set-up">How to set up a TAK server</h2>
<p>For every screen and question in order, follow <a href="/self-host-tak-server.html">How to self-host a TAK server</a>. In short:</p>
<ol>
<li>Get a fresh Ubuntu server and sign in as a normal user with sudo.</li>
<li>Run the CROW installer:
<pre><code>{INSTALL_CMD}</code></pre></li>
<li>Answer its questions, then sign in at the address it prints and set your own password.</li>
<li>Add your users, and have each one scan a QR code in ATAK, or import a connection package in iTAK or WinTAK.</li>
</ol>
<p>Every step, plus Rocky Linux, containers and offline installs: <a href="/install.html">Install a free TAK server</a>. Then <a href="/connect-atak-itak-wintak.html">connect ATAK, iTAK and WinTAK</a>.</p>
""",
        "faq": [
            ("What does TAK stand for?",
             "Team Awareness Kit, also called the Tactical Assault Kit in military use. ATAK is the Android app, iTAK is for iPhone and iPad, and WinTAK is for Windows."),
            ("Is a TAK server free?",
             "It can be. CROW, OpenTAKServer and FreeTAKServer are free, open-source software, and so is the official TAK Server. You still need a machine to run it on. Hosted services charge for running it for you, though some have a free tier."),
            ("What is the difference between a TAK server and an ATAK server?",
             "Nothing. ATAK is the Android app, and the server it connects to is a TAK server. The same server also works with iTAK and WinTAK."),
            ("Can I run a TAK server at home?",
             "Yes. CROW runs on a mini PC or a virtual machine. Devices away from home reach it over a VPN, or through ports you forward on your router. Raspberry Pi is untested with CROW; TAK Server, OpenTAKServer and FreeTAKServer document it."),
            ("Does a TAK server need the internet?",
             'No. It can run on a closed network. See <a href="/offline-tak-server.html">Offline and air-gapped TAK server</a>.'),
        ],
        "related": [("/download.html", "Download CROW"), ("/free-tak-server.html", "Free and open-source TAK servers"), ("/install.html", "Install CROW"), ("/compare.html", "How CROW compares"), ("/connect-atak-itak-wintak.html", "Connect ATAK, iTAK and WinTAK")],
    },
    # ------------------------------------------------------------------
    {
        "path": "/offline-tak-server.html",
        "short": "Offline / air-gapped TAK server",
        "title": "Offline, air-gapped TAK server install",
        "description": "Install a free TAK server with no internet: the CROW offline bundle for Ubuntu and Rocky / RHEL 9, offline Federation Hub, and turning the web map off.",
        "h1": "Offline and air-gapped TAK server",
        "answer": "Yes, you can run a TAK server with no internet at all. CROW, the free TAK server by C4 Raven, has an offline bundle: one file that holds the server and everything it needs. Download it on a connected computer, copy it to the server, and run one command. Devices then enroll over your own network with a QR code, and the web map can be turned off so no browser contacts a public map server.",
        "body": f"""
<h2 id="what-you-need">What you need</h2>
<ul>
<li>A server with a fresh Ubuntu 24.04, 25.10 or 26.04 (amd64), or Rocky, Alma or RHEL 9 (x86_64). Both are tested in every release; arm64 is untested.</li>
<li>At least 20 GB free disk and 4 GB of memory. The offline install itself takes about 2 to 2.5 GB.</li>
<li>A normal user with sudo, not root.</li>
<li>The CROW server bundle for your system from the <a href="{RELEASES}">Releases page</a>. The name says which system it is for: <code>noble</code> = Ubuntu 24.04, <code>questing</code> = 25.10, <code>resolute</code> = 26.04, <code>el9</code> = Rocky / Alma / RHEL 9.</li>
</ul>

<h2 id="steps">Step by step</h2>
<ol>
<li>On a computer with internet, download <code>c4raven-server-offline_&lt;version&gt;_&lt;system&gt;.tar</code> from the <a href="{RELEASES}">Releases page</a>.</li>
<li>Copy it to <code>~/Downloads</code> on the offline server (USB drive, internal file share, whatever your network allows).</li>
<li>Unpack it and run its installer. For Ubuntu 24.04:
{_code("cd ~/Downloads &amp;&amp; tar -xf c4raven-server-offline_*_noble_amd64.tar\ncd c4raven-server-offline_*_noble_amd64 &amp;&amp; sudo ./install.sh")}
On Rocky / RHEL 9 use the <code>el9_x86_64</code> file the same way.</li>
<li>Answer the installer's questions. Turn the web map off if browsers must never fetch map tiles from public servers (OpenStreetMap, Google, Esri, CARTO); you can also change it later with <code>RAVEN_MAP_ENABLE</code> in <code>config.yml</code>. On Rocky / RHEL 9 the installer asks only about Federation Hub; turn the map off afterwards with <code>sudo c4raven-setup --edit</code>.</li>
<li>Open the address it prints and sign in as <code>Admin</code> with the password <code>password</code>. CROW makes you set your own password straight away.</li>
</ol>

<h2 id="devices">Connecting devices with no internet</h2>
<p>With no internet there is no Let's Encrypt certificate, so devices reach the server by its IP address or a local name. CROW handles this with its own certificate authority: in the web console, scan the <strong>Connect over VPN / IP</strong> QR code with ATAK. It downloads a small connection package from port 8080 and enrolls the device with CROW's CA, so the IP address needs no publicly trusted certificate. iTAK and WinTAK import the same connection package. See <a href="/connect-atak-itak-wintak.html">Connecting ATAK, iTAK and WinTAK</a>.</p>

<h2 id="federation-hub">Federation Hub offline</h2>
<p>To link the offline server to other TAK servers on the same closed network, you need two more files in <code>~/Downloads</code> next to the CROW bundle:</p>
<ul>
<li>The Federation Hub bundle, <code>federation-hub-offline_&lt;version&gt;_&lt;system&gt;.tar</code>, from the same Releases page. It installs only what the hub needs.</li>
<li>Federation Hub itself, from your <a href="https://tak.gov">TAK.gov</a> account: <code>takserver-fed-hub_&lt;version&gt;_all.deb</code> on Ubuntu, or the <code>.rpm</code> or Docker <code>.zip</code> on Rocky. It is licensed by TAK.gov, so CROW can't ship it.</li>
</ul>
<p>The offline installer then asks whether to set up Federation Hub. More in <a href="/tak-server-federation.html">TAK server federation</a>.</p>

<h2 id="containers">Offline in a container</h2>
<p>Prefer Podman or Docker? The Releases page also has a ready-made container image, <code>c4raven-server-container_&lt;version&gt;_x86_64.tar</code>, that loads with no internet. See <a href="/tak-server-docker.html">TAK server in Docker or Podman</a>.</p>

<h2 id="updates">Updates</h2>
<p>A server installed from the offline bundle is updated with a newer offline bundle: copy it across and run its <code>install.sh</code> the same way.</p>
""",
        "faq": [
            ("Can a TAK server work without internet?",
             "Yes. A TAK server only needs a network that its devices can reach, such as a LAN, a VPN or an IP radio network. CROW installs from an offline bundle and enrolls devices over that network with a QR code."),
            ("Does CROW contact the internet once it is installed offline?",
             "No. A running CROW server sends no telemetry to C4 Raven, and the offline bundle needs no download to install. With the web map turned off, browsers that open the web console fetch no map tiles from public map servers."),
            ("How do I update an offline TAK server?",
             "Download a newer offline bundle on a connected computer, copy it to the server and run its install.sh. It is the same steps as the first install."),
            ("Can I federate offline servers?",
             "Yes, if the servers can reach each other on your network. Install Federation Hub from the offline Federation Hub bundle plus the Federation Hub file from TAK.gov."),
        ],
        "related": [("/install.html", "Install CROW"), ("/tak-server-federation.html", "TAK server federation"),
                    ("/guide/connecting-a-tak-device.html", "User guide: Connecting a TAK device")],
    },
    # ------------------------------------------------------------------
    {
        "path": "/tak-server-federation.html",
        "short": "TAK server federation (Federation Hub)",
        "title": "TAK server federation with Federation Hub",
        "description": "Federate TAK servers with Federation Hub: link a free CROW server to another CROW or TAK Server, swap CA certificates, open port 9102, choose who shares.",
        "h1": "TAK server federation with Federation Hub",
        "answer": "Federation lets devices on two TAK servers see each other: positions, markers and chat. CROW federates through TAK Server Federation Hub, which links servers in a hub-and-spoke layout instead of each server connecting to every other. The CROW installer sets Federation Hub up for you, and the Federation Hub page in the web console walks you through connecting a partner: swap CA certificates, decide which one side connects, and choose which users share.",
        "body": f"""
<h2 id="what-raven-federates-with">What CROW can federate with</h2>
<ul>
<li><strong>Another CROW server</strong> with its own Federation Hub (recommended).</li>
<li><strong>A TAK Server</strong> that runs its own TAK Federation Hub. CROW links to their hub, which passes the data on to their TAK Server. CROW does not link to a TAK Server without a hub.</li>
</ul>

<h2 id="install-hub">1. Install Federation Hub</h2>
<p>Federation Hub is licensed software from <a href="https://tak.gov">TAK.gov</a>, so you need a TAK.gov account to download it. Download <code>takserver-fed-hub_&lt;version&gt;_all.deb</code> (on Rocky / RHEL 9 the <code>.rpm</code>; on either, the Federation Hub Docker <code>.zip</code> also works) and put it in <code>~/Downloads</code> <strong>before</strong> you run the CROW installer. The installer finds it and sets the hub up as its last step. Already installed CROW? Run <code>install-fedhub.sh</code> from the updater. No internet? See <a href="/offline-tak-server.html#federation-hub">Federation Hub offline</a>.</p>

<h2 id="before">2. Before you connect</h2>
<ul>
<li><strong>Open the federation port</strong> on the server that is dialled: 9102/tcp, on both a CROW hub and a TAK Federation Hub. The CROW installer opens 9100 to 9102 in ufw or firewalld. A cloud firewall or router port forward you open yourself.</li>
<li><strong>Use the exact host name.</strong> Each hub's certificate is issued for exactly one name or IP address, shown on the Federation Hub page under <strong>Partners connect to</strong>. Another DNS name for the same machine, or the IP instead of the name, fails the certificate check.</li>
<li><strong>Agree who connects.</strong> One side dials, the other waits. Never both: the hub drops the duplicate connection and the link keeps dropping. Pick the side that can get through the other's firewall.</li>
</ul>

<h2 id="connect">3. Connect a server</h2>
<ol>
<li>In the web console, open <strong>Federation Hub</strong> and click <strong>Connect a server</strong>.</li>
<li>Choose the server type: <strong>CROW</strong> or <strong>TAK Server</strong>.</li>
<li><strong>Swap certificates:</strong> click <strong>Download instructions for the other admin</strong> and send them the zip. It holds the steps and your CA file. Upload the CA file they send back, and name the partner.</li>
<li><strong>Who connects:</strong> choose <strong>We connect to them</strong> (type their hub's address, port 9102, and click <strong>Test reachability</strong>) or <strong>They connect to us</strong> (give them the address CROW shows, exactly as shown).</li>
<li><strong>What to share:</strong> leave <strong>What we accept from them</strong> on <strong>Everything</strong>. What you send is decided by Users routing (step 4): nothing is shared until you route users.</li>
<li>Click <strong>Connect</strong>. CROW adds the partner to the hub's active policy straight away; other partners stay connected.</li>
</ol>

<h2 id="users-routing">4. Choose who shares: Users routing</h2>
<p>Since CROW 2.5.27, only users you route to a partner share with it. Open <strong>Federation Hub</strong> &gt; <strong>Users routing</strong>, tick users on the left and click <strong>Add selected</strong> on the partner's card. Those users' devices send to that partner and receive what it sends. A partner with no routed users shares nothing either way. Routes are per user, so every TAK device the user signs in on is shared.</p>

<h2 id="troubleshooting">If data does not flow</h2>
<ul>
<li>No users routed to the partner: route them on <strong>Users routing</strong>.</li>
<li>Both sides dialling: the partner card warns "Both servers are dialling each other". Remove the partner and connect again with one side waiting.</li>
<li>Wrong host name: connect to the exact name under <strong>Partners connect to</strong>.</li>
<li>Port 9102 closed on the side being dialled.</li>
</ul>
<p>The Federation Hub page has a <strong>Check connection</strong> button that runs every check and names the fix. Full detail: <a href="{SETUP_DOCS}/federation.md">Connecting C4 Raven servers with Federation Hub</a> and <a href="{SETUP_DOCS}/federation-tak-server.md">Connect CROW to a TAK Server</a>.</p>
""",
        "faq": [
            ("What is TAK Federation Hub?",
             "TAK Server Federation Hub, from the TAK Product Center, manages federation in a hub-and-spoke layout: TAK servers connect to the hub instead of directly to each other. CROW installs and manages it for you."),
            ("Do I need a TAK.gov account for federation?",
             "Yes, to download Federation Hub, which is licensed by TAK.gov. CROW itself needs no TAK.gov account."),
            ("Can a free TAK server federate with an official TAK Server?",
             "Yes. CROW federates with a TAK Server that runs TAK Federation Hub. CROW links to their hub, which passes the data on to their TAK Server."),
            ("What port does TAK federation use?",
             "CROW's hub and TAK Federation Hub accept partners on 9102/tcp. The CROW installer opens 9100 to 9102 when Federation Hub is installed."),
            ("Why do both servers show connected but no devices appear?",
             "In CROW 2.5.27 and later, only users routed to a partner share with it. Route users on the Federation Hub page's Users routing tab."),
        ],
        "related": [("/guide/administration.html#federation-hub", "User guide: Federation Hub page"),
                    ("/compare.html", "How CROW compares"), ("/install.html#federation-hub", "Install Federation Hub")],
    },
    # ------------------------------------------------------------------
    {
        "path": "/connect-atak-itak-wintak.html",
        "short": "Connect ATAK, iTAK and WinTAK",
        "title": "Connect ATAK, iTAK and WinTAK to a TAK server",
        "description": "Connect ATAK, iTAK, WinTAK, TAKX and CloudTAK to a free TAK server: Quick Connect, QR code enrollment over a VPN or IP, connection packages and ports.",
        "h1": "Connect ATAK, iTAK and WinTAK to a TAK server",
        "answer": "TAK devices connect to a CROW server over TLS on port 8089 with a certificate from the server. CROW issues that certificate for you: with a domain name, ATAK users use Quick Connect with the domain, username and password; without one, they scan the Connect over VPN / IP QR code in the web console. iTAK and WinTAK import a connection package from the same window. TAKX and CloudTAK sign in with a username and password.",
        "body": f"""
<div class="callout"><p class="callout-title">No server yet?</p><p><a href="/self-host-tak-server.html">How to self-host a TAK server</a> shows how to set one up from an empty computer, then connect ATAK.</p></div>
<h2 id="first">First: a user account</h2>
<p>An administrator adds the user on the <strong>Users</strong> page. The new user signs in to the web console once and sets their own password. Until they do, TAKX and CloudTAK sign-in is refused; ATAK, iTAK and WinTAK enroll and work straight away. See <a href="/guide/administration.html#users">Users</a>.</p>

<h2 id="atak-domain">ATAK with a domain name: Quick Connect</h2>
<p>If the installer was given a domain name and got a Let's Encrypt certificate for it:</p>
<ol>
<li>In ATAK, add a server with <strong>Quick Connect</strong>.</li>
<li>Type the domain, for example <code>tak.example.org</code>, and the user's username and password.</li>
<li>ATAK enrolls for its certificate on port 8446 and connects on 8089.</li>
</ol>
<p>Quick Connect only works with the domain name, not with an IP address.</p>

<h2 id="atak-qr">ATAK over a VPN or by IP address: one QR scan</h2>
<ol>
<li>An administrator opens <strong>Users</strong> in the web console, chooses <strong>Enroll device</strong> from the user's menu, then <strong>Connect over VPN / IP</strong>, and presses <strong>Generate</strong>.</li>
<li>Scan it with ATAK, and enter the username and password once.</li>
</ol>
<p>ATAK downloads a small connection package over plain HTTP on port 8080. It contains the server's own CA certificate and enrolls with that CA as the only one ATAK trusts for this server, so a bare IP address needs no publicly trusted certificate. This is how servers on VPNs, radio networks and closed networks onboard devices.</p>

<h2 id="itak">iTAK (iPhone and iPad)</h2>
<p>Download the connection package from the same window and import it in iTAK with <strong>Upload Server Package</strong>.</p>

<h2 id="wintak">WinTAK (Windows)</h2>
<p>Download the connection package and import it in WinTAK as a data package.</p>

<h2 id="takx-cloudtak">TAKX and CloudTAK</h2>
<p>They sign in with the user's username and password, after the user has changed the first password in the web console.</p>

<h2 id="ports">Ports to open</h2>
<p>The CROW installer opens these in ufw or firewalld. A cloud firewall or router you open yourself.</p>
{PORTS_TABLE}

<h2 id="lost-device">A lost device</h2>
<p>Revoke its certificate on the Users page: the device is disconnected straight away and can't enroll again. With the free <a href="/plugins.html">CROW Remote Clear plugin</a>, an admin can also wipe ATAK content on the device. See <a href="/guide/administration.html#revoking-certificates">Revoking certificates</a>.</p>
""",
        "faq": [
            ("Can iTAK connect to a free TAK server?",
             "Yes. iTAK connects to CROW by importing the connection package from the web console with Upload Server Package."),
            ("Do I need a domain name for a TAK server?",
             "No. Without a domain, ATAK scans CROW's Connect over VPN / IP QR code and enrolls with the server's own certificate authority. A domain lets ATAK use Quick Connect instead."),
            ("Why does ATAK Quick Connect fail with an IP address?",
             "Quick Connect needs the domain name that the server's Let's Encrypt certificate was issued for. For an IP address, use the Connect over VPN / IP QR code."),
            ("What port does ATAK connect to?",
             "8089 (TLS). Enrollment uses 8446, the VPN / IP QR code uses 8080, and data packages and missions use 8443."),
            ("Which TAK apps work with CROW?",
             "ATAK (Android), iTAK (iPhone and iPad), WinTAK (Windows), TAKX, TAKAware, CloudTAK and PyTAK."),
        ],
        "related": [("/guide/connecting-a-tak-device.html", "User guide: Connecting a TAK device"),
                    ("/guide/administration.html#enrolling-users-and-devices", "User guide: Enrolling users and devices"),
                    ("/faq.html", "FAQ")],
    },
    # ------------------------------------------------------------------
    {
        "path": "/tak-server-rocky-linux.html",
        "short": "TAK server on Rocky Linux / RHEL 9",
        "title": "TAK server on Rocky Linux, AlmaLinux and RHEL 9",
        "description": "Install the free CROW TAK server on Rocky Linux, AlmaLinux or RHEL 9 with one command or offline, with Federation Hub from the .rpm, and VM notes.",
        "h1": "TAK server on Rocky Linux, AlmaLinux and RHEL 9",
        "answer": "CROW installs on Rocky Linux 9, AlmaLinux 9 and RHEL 9 (x86_64) with one command, or offline from an el9 bundle. The installer downloads the release, checks its sha256, asks a few questions (including whether to install Federation Hub) and prints the address to sign in at. Ubuntu is still CROW's main tested platform, so treat your first Rocky server as a trial run.",
        "body": f"""
<h2 id="install">Install</h2>
<p>As a normal user who can run sudo (it asks for your password):</p>
{_code(ROCKY_CMD)}
<p>It finds the latest release, downloads <code>c4raven-server-online_&lt;version&gt;_el9.tar.gz</code>, checks its sha256 against the release's <code>SHA256SUMS</code>, and runs its installer. That checks the machine before changing anything, asks up to six questions, adds the package repositories, installs the <code>c4raven-server</code> package, sets the server up and checks that it works. If it stops, fix what it names and run it again.</p>
<p>Then sign in as <code>Admin</code> with the password <code>password</code> and set your own.</p>
<p>Without questions, for scripted installs:</p>
{_code(ROCKY_CMD.replace(" | bash", " | RAVEN_DOMAIN=tak.example.org bash -s -- --yes"))}

<h2 id="offline">No internet</h2>
<p>Download <code>c4raven-server-offline_&lt;version&gt;_el9_x86_64.tar</code> from the <a href="{RELEASES}">Releases page</a>, copy it to the server, then:</p>
{_code("tar -xf c4raven-server-offline_*_el9_x86_64.tar\ncd c4raven-server-offline_*_el9_x86_64 &amp;&amp; sudo ./install.sh")}
<p>More in <a href="/offline-tak-server.html">Offline and air-gapped TAK server</a>.</p>

<h2 id="federation-hub">Federation Hub on Rocky</h2>
<p>Put the Federation Hub <code>.rpm</code> (or its Docker <code>.zip</code>) from your TAK.gov account in <code>~/Downloads</code> first. The Rocky installer asks whether to install it. Already installed? Run <code>bash /usr/local/lib/c4raven-updater/install-fedhub.sh</code>. See <a href="/tak-server-federation.html">TAK server federation</a>.</p>

<h2 id="vm">Running Rocky 9 in a VM</h2>
<p>Rocky 9 needs an x86-64-v2 processor. On Proxmox, give the VM at least <code>x86-64-v2-AES</code> (the default); <code>kvm64</code> and <code>qemu64</code> stop with "CPU does not support x86-64-v2". CROW's container image has no such requirement.</p>

<h2 id="update">Update</h2>
<p>Run the same install command again. It installs a newer release when there is one, and otherwise brings the code up to date.</p>

<h2 id="containers">Prefer Podman?</h2>
<p>CROW also runs as one container under root Podman on Rocky 9 (<code>sudo dnf install podman</code>). See <a href="/tak-server-docker.html">TAK server in Docker or Podman</a>.</p>

<p>Full notes: <a href="{SETUP_DOCS}/rocky-el9.md">Rocky / Alma / RHEL 9</a> in the setup repository.</p>
""",
        "faq": [
            ("Does the TAK server run on RHEL 9?",
             "CROW installs on Rocky Linux 9, AlmaLinux 9 and RHEL 9 on x86_64, with one command or from the offline el9 bundle. Ubuntu is the platform it is tested on most."),
            ("Does CROW run on Ubuntu 22.04 or Debian 12?",
             "No. CROW needs Python 3.11.5 or newer, which they don't have. Supported systems are Ubuntu 24.04, 25.10 and 26.04, and Rocky, Alma or RHEL 9."),
            ("Does it run on ARM or a Raspberry Pi?",
             "CROW runs on amd64 / x86_64. arm64 is untested."),
        ],
        "related": [("/install.html", "Install CROW"), ("/tak-server-docker.html", "TAK server in Docker or Podman"),
                    ("/offline-tak-server.html", "Offline TAK server")],
    },
    # ------------------------------------------------------------------
    {
        "path": "/tak-server-docker.html",
        "short": "TAK server in Docker / Podman",
        "title": "TAK server in Docker or Podman",
        "description": "Run the free CROW TAK server in Docker or Podman: build or load the image (also offline), its ports, the data volume, backups, upgrades and limits.",
        "h1": "TAK server in Docker or Podman",
        "answer": "CROW runs as one container under Docker or root Podman. Build the image with the script in the setup repository, or load the ready-made image from the Releases page with no internet. The database, configuration, certificate authority, uploads and recordings live in one volume, so upgrading means running the new image against the same volume, and devices stay enrolled.",
        "body": f"""
<h2 id="build">Build and start</h2>
<p>On a machine with Docker or Podman (on Rocky, Alma or RHEL 9: <code>sudo dnf install podman</code>), get the <a href="{SETUP}">setup repository</a>, build the image and start it:</p>
{_code("git clone https://github.com/C4-Raven/c4raven-server-setup.git\ncd c4raven-server-setup\nsudo packaging/docker/build-server-image.sh\nsudo packaging/docker/run-server.sh")}
<p>The build needs internet and about 3 GB of memory. Open the address the script prints and sign in as <code>Admin</code> with the password <code>password</code>; you set your own password first.</p>
<p>With Podman, run both scripts as root: CROW uses ports 80 and 443, and root's containers can start at boot. Rootless Podman is not supported.</p>

<h2 id="offline">Ready-made image, also with no internet</h2>
<p>Download <code>c4raven-server-container_&lt;version&gt;_x86_64.tar</code> from the <a href="{RELEASES}">Releases page</a>, copy it to the machine, and there:</p>
{_code("tar -xf c4raven-server-container_*_x86_64.tar\ncd c4raven-server-container_*/\nsudo ./run-server.sh c4raven-server-image.tar.gz")}
<p>An image saved by Podman loads in Docker and the other way round.</p>

<h2 id="ports">Ports</h2>
<p>Podman and Docker open the published ports in firewalld themselves.</p>
<div class="table-wrap"><table>
<tr><th scope="col">Port</th><th scope="col">Used for</th></tr>
<tr><td>80, 443</td><td>Web console</td></tr>
<tr><td>8089</td><td>ATAK, WinTAK and iTAK devices (TLS)</td></tr>
<tr><td>8443</td><td>Marti API (client certificate)</td></tr>
<tr><td>8446</td><td>Certificate enrollment</td></tr>
<tr><td>8080</td><td>Onboarding over a VPN</td></tr>
<tr><td>8554, 8322, 1935, 1936</td><td>Video: RTSP, RTSPS, RTMP, RTMPS</td></tr>
<tr><td>8189/udp, 8890/udp</td><td>Video: WebRTC, SRT</td></tr>
<tr><td>8088</td><td>Unencrypted devices; only with <code>RAVEN_ENABLE_TCP_STREAMING_PORT=True</code></td></tr>
</table></div>

<h2 id="data">Data, backups and upgrades</h2>
<p>Everything to keep is in the volume <code>c4raven-data</code>: the database, <code>config.yml</code>, the certificate authority, uploads and recordings. The image contains no password or key; they are made on first start, in the volume.</p>
<p>To upgrade, build or copy the new image and run <code>run-server.sh</code> again. It dumps the database inside the volume, replaces the container and keeps the volume. To back up, stop the container and export the volume:</p>
{_code("sudo podman stop c4raven\nsudo podman volume export c4raven-data -o raven-data.tar\nsudo podman start c4raven")}
<p>With Docker, replace <code>podman</code> with <code>docker</code>.</p>

<h2 id="limits">Limits</h2>
<ul>
<li>No Let's Encrypt inside the container: the web console uses CROW's own certificate. For a public certificate, put a reverse proxy in front.</li>
<li>Federation Hub is not in this image. For federation, install CROW on the host instead (<a href="/install.html">Ubuntu</a> or <a href="/tak-server-rocky-linux.html">Rocky</a>).</li>
<li>The VPN onboarding page shows the container's own address; type the server's address instead.</li>
</ul>
<p>The image runs on any 64-bit x86 processor, so a VM does not need its processor type set to <code>host</code>.</p>

<h2 id="existing">Next to a TAK Server in containers</h2>
<p>Already run TAK Server in Docker or Podman? A second image, <code>c4raven-tak</code>, adds CROW's web console and extras beside it. Full detail: <a href="{SETUP_DOCS}/containers.md">CROW in containers</a>.</p>
""",
        "faq": [
            ("Is there a Docker image for a free TAK server?",
             "Yes. CROW builds one container image with the whole server in it, for Docker or root Podman, and a ready-made image file is on the Releases page."),
            ("Does CROW support rootless Podman?",
             "No. Run CROW's container scripts as root, because CROW uses ports 80 and 443 and root's containers can start at boot."),
            ("How do I upgrade the CROW container?",
             "Build or load the new image and run run-server.sh again. It dumps the database inside the volume, replaces the container and keeps the volume, so devices stay enrolled."),
        ],
        "related": [("/install.html", "Install CROW"), ("/tak-server-rocky-linux.html", "Rocky Linux / RHEL 9"),
                    ("/offline-tak-server.html", "Offline TAK server")],
    },
    # ------------------------------------------------------------------
    {
        "path": "/free-tak-server.html",
        "short": "Free TAK server options",
        "title": "Free and open-source TAK servers compared",
        "description": "Is there a free TAK server? The options you can host yourself: CROW, TAK Server, OpenTAKServer and FreeTAKServer, their licences and how to choose.",
        "h1": "Free and open-source TAK servers",
        "answer": "Yes, there are free TAK servers you can host yourself. The official TAK Server from the TAK Product Center has GPL-3.0 source on GitHub, with release packages from TAK.gov for account holders. The open-source alternatives install without a TAK.gov account: CROW by C4 Raven (GPL-3.0-or-later), OpenTAKServer (GPL-3.0) and FreeTAKServer (EPL-2.0). All of them work with ATAK, iTAK and WinTAK.",
        "body": f"""
<h2 id="options">The options</h2>
<div class="table-wrap"><table>
<tr><th scope="col">Server</th><th scope="col">Made by</th><th scope="col">Licence</th><th scope="col">Get it from</th></tr>
<tr><th scope="row">CROW</th><td>C4 Raven</td><td>GPL-3.0-or-later</td><td><a href="{SETUP}">GitHub</a>, one-command install</td></tr>
<tr><th scope="row">TAK Server</th><td>TAK Product Center</td><td>GPL-3.0 source on GitHub</td><td>Release packages from <a href="https://tak.gov">TAK.gov</a> (account required)</td></tr>
<tr><th scope="row">OpenTAKServer</th><td>Brian Wallen and contributors</td><td>GPL-3.0</td><td><a href="https://github.com/brian7704/OpenTAKServer">GitHub</a></td></tr>
<tr><th scope="row">FreeTAKServer</th><td>FreeTAKTeam</td><td>EPL-2.0</td><td><a href="https://github.com/FreeTAKTeam/FreeTakServer">GitHub</a></td></tr>
</table></div>

<h2 id="raven">CROW</h2>
<p>CROW is free, open-source TAK server software made by C4 Raven. It installs on Ubuntu 24.04 to 26.04 or Rocky / Alma / RHEL 9 with one command, from a .deb, in a container, or <a href="/offline-tak-server.html">completely offline</a>. Everything is run from a web console: users, groups, certificates, QR-code enrollment (including over a VPN or by IP address), data packages, missions, device profiles, plugin updates, video, a radio Network page and <a href="/tak-server-federation.html">federation through Federation Hub</a>. CROW began as a fork of OpenTAKServer and has since been almost entirely rewritten and extended. It can also <a href="/install.html#existing-tak-server">run on top of an existing TAK Server</a>.</p>

<p>First time running a server? <a href="/self-host-tak-server.html">How to self-host a TAK server</a> shows every screen, from an empty computer to ATAK connected.</p>
<h2 id="tak-server">TAK Server</h2>
<p>The official server from the TAK Product Center, written in Java. Organisations that must run the official server use it. Its documentation covers large deployments (a two-server install for more than 500 users), hardened containers on IronBank, Federation Hub, and WebTAK, a full TAK client in the browser.</p>

<h2 id="opentakserver">OpenTAKServer</h2>
<p>An open-source Python TAK server with a web UI, by Brian Wallen and contributors. It documents Raspberry Pi and ARM installs, a web UI translated into many languages, and a Meshtastic integration. CROW began as a fork of it.</p>

<h2 id="freetakserver">FreeTAKServer</h2>
<p>An open-source Python TAK server by FreeTAKTeam, with a web admin and a WebMap. It installs from pip or with a ZeroTouch installer. A Windows install is documented but not officially supported.</p>

<h2 id="choose">How to choose</h2>
<ul>
<li><strong>You must run the official server:</strong> TAK Server. CROW can still add its web console on top, or federate with it.</li>
<li><strong>Raspberry Pi or ARM:</strong> TAK Server, OpenTAKServer and FreeTAKServer document it. CROW runs on amd64 / x86_64.</li>
<li><strong>Windows:</strong> OpenTAKServer has an installer.</li>
<li><strong>No TAK.gov account, a closed network, or everything in a web console:</strong> CROW.</li>
<li><strong>No server of your own:</strong> a free hosted service, below.</li>
</ul>

<h2 id="cost">What a free TAK server still costs</h2>
<p>The software is free, but you still need a machine to run it on, someone to install updates, and backups. With CROW a domain name is optional. Before you choose any server, check when it was last updated, because a server on the internet needs security fixes. Latest releases: CROW 2.5.29 (December 2026), TAK Server 5.7 on GitHub (April 2026), OpenTAKServer 1.8.4 (December 2026) and FreeTAKServer 2.2.1 (May 2024).</p>

<h2 id="hosted">Free hosted TAK servers</h2>
<p>If you don't want to run a server, some services host one. <a href="https://trytak.org">TryTAK.org</a> is a free community server for search and rescue, CERT and volunteer responders. <a href="https://getargustak.com/pricing">ArgusTAK</a> has a free tier for five connected devices. CivTAK lists a <a href="https://www.civtak.org/community-tak-server">community TAK server</a> for trying things out. With a hosted service your positions and messages pass through someone else's server; with one you host yourself they stay on yours.</p>
<p>Feature by feature, with a source for every mark: <a href="/compare.html">How CROW compares</a>.</p>
""",
        "faq": [
            ("Is TAK Server free?",
             "TAK Server's source is on GitHub under GPL-3.0, and its release packages are downloaded from TAK.gov, which needs an account. CROW, OpenTAKServer and FreeTAKServer are free and install without a TAK.gov account."),
            ("What is the best free TAK server?",
             "It depends on your needs. CROW suits teams that want one-command or offline installs, QR enrollment and federation from a web console; TAK Server, OpenTAKServer and FreeTAKServer document Raspberry Pi installs; TAK Server is the official server. The compare page lists features with sources."),
            ("Can I switch between TAK servers later?",
             "Devices are enrolled with each server's own certificates, so moving to another server means enrolling devices again. CROW can federate with TAK Servers, so both can run side by side."),
        ],
        "related": [("/compare.html", "How CROW compares"), ("/install.html", "Install CROW"), ("/faq.html", "FAQ")],
    },
]


TOPICS.insert(0, self_host.TOPIC)


def _strip(html_text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html_text)).strip()


def crumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": name, "item": BASE + path}
        for i, (path, name) in enumerate(items, 1)]}


def faq_ld(faq):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": _strip(a)}} for q, a in faq]}


def topic_pages(page, esc):
    out = {}
    for t in TOPICS:
        if t is self_host.TOPIC:
            out[t["path"]] = self_host.render(page, crumbs, faq_ld)
            continue
        faq = "".join(f'<h3>{esc(q)}</h3><p>{a}</p>' for q, a in t["faq"])
        related = "".join(f'<li><a href="{p}">{esc(n)}</a></li>' for p, n in t["related"])
        others = "".join(f'<li><a href="{o["path"]}">{esc(o["short"])}</a></li>' for o in TOPICS if o is not t)
        content = f"""
<p class="eyebrow"><a href="/">CROW</a> · How-to</p>
<h1>{esc(t["h1"])}</h1>
<p class="lede">{esc(t["answer"])}</p>
<div class="cta"><a class="btn primary" href="/install.html">Install CROW free</a><a class="btn" href="/download.html">Downloads</a></div>
{t["body"]}
<h2 id="faq">Questions</h2>
<div class="qa">{faq}</div>
<h2 id="related">Related</h2>
<ul class="link-list">{related}</ul>
<p class="small">More how-to pages:</p>
<ul class="link-list small">{others}</ul>
<p>Questions: <a href="{DISCORD}">Discord</a> or <a href="mailto:support@c4raven.net">support@c4raven.net</a>.</p>
"""
        ld = [crumbs([("/", "CROW"), (t["path"], t["short"])]), faq_ld(t["faq"])]
        out[t["path"]] = page(t["path"], t["title"], t["description"], content, jsonld=ld)
    return out
