"""The Rocky Linux, Docker and Podman install guides, in the style of the Ubuntu one.

Shared sections (sign-in, users, devices...) come from self_host.py; importing this
module adds the three guides to self_host.GUIDES, which also feeds the chooser at the
top of every guide.

Everything here was run on 24 December 2026 with CROW 2.5.29 on test VMs: Rocky Linux
9.9 from its minimal ISO, Docker 29 on Ubuntu Server 26.04, and Podman 5.8 on Rocky 9.9.
The "How we tested this guide" boxes list what was not tested; keep them true.
"""
import self_host as sh
from self_host import DISCORD, GITHUB, SETUP, Guide, cards, chooser, cmd, fig, note, question

VERSION = "2.5.29"   # build_site.py sets the current release
ROCKY_CMD = "curl -fsSL https://raw.githubusercontent.com/C4-Raven/c4raven-server-setup/master/install-rocky.sh | bash"
UBUNTU_PAGE = "/self-host-tak-server.html"
ROCKY_PAGE = "/tak-server-rocky-linux.html"
DOCKER_PAGE = "/tak-server-docker.html"
PODMAN_PAGE = "/tak-server-podman.html"


def swap(text, *pairs):
    """Replace shared wording for one guide; stops the build if the wording has moved."""
    for old, new in pairs:
        assert text.count(old) == 1, (text.count(old), old)
        text = text.replace(old, new)
    return text


def hero(g, lede, cta, facts, caption):
    f = "".join(f"<li><strong>{a}</strong><span>{b}</span></li>" for a, b in facts)
    c = "".join(f'<a class="btn{" primary" if i == 0 else ""}" href="{h}">{t}</a>' for i, (h, t) in enumerate(cta))
    return f"""
<section class="gh-hero">
<p class="eyebrow"><a href="/">CROW</a> · Complete guide</p>
<h1>{g.h1}</h1>
<p class="lede">{lede}</p>
{chooser(g)}
<div class="cta">{c}</div>
{fig("crow-map", "A self-hosted TAK server running: the CROW web console map with two connected devices, ALPHA 1 and BRAVO 1", caption, eager=True)}
<ul class="facts">{f}</ul>
</section>"""


def need_table(rows):
    return '<div class="table-wrap"><table>' + "".join(f'<tr><th scope="row">{a}</th><td>{b}</td></tr>' for a, b in rows) + "</table></div>"


def next_links(g):
    others = "".join(f'<li><a href="{x.path}">{x.h1}</a></li>' for x in sh.GUIDES if x is not g)
    return f"""
<h2 id="next">What next</h2>
<ul class="link-list">
<li><a href="/connect-atak-itak-wintak.html">Connect ATAK, iTAK and WinTAK</a> in more detail</li>
<li><a href="/guide/">The CROW user guide</a>: every page of the web console</li>
{others}
<li><a href="/offline-tak-server.html">Offline and air-gapped TAK server</a></li>
<li><a href="{SETUP}">CROW on GitHub</a></li>
</ul>"""


def tested(*paras):
    return '\n<div class="callout tested"><p class="callout-title">How we tested this guide</p>' + "".join(f"<p>{p}</p>" for p in paras) + "</div>"


HELP = f'<p>Still stuck? Ask on <a href="{DISCORD}">Discord</a> or email <a href="mailto:support@c4raven.net">support@c4raven.net</a>. If you\'d rather not run a server at all, C4 Raven also <a href="https://www.c4raven.net">hosts TAK servers</a>.</p>'
RAVEN_NOTE = note("Why does it say “Raven”?", "CROW is the TAK server. C4 Raven is the company that makes it. Some file, service and command names still use <code>raven</code>. It's the same thing.")


# ---------------------------------------------------------------------------
# Rocky Linux
# ---------------------------------------------------------------------------
def rocky_body(g):
    top = hero(g, "To run a TAK server on Rocky Linux, install Rocky Linux 9 on a spare PC or a virtual machine, update it, then run one command to install CROW, a free and open-source TAK server. You answer five questions, sign in from a browser, and connect ATAK, iTAK or WinTAK. AlmaLinux 9 and RHEL 9 use the same command. This guide shows every screen, starting from an empty computer.",
               [("#where", "Start from nothing"), ("#install", "I already have Rocky 9"), ("#questions", "Explain the questions")],
               [("Free", "No licence, no user limit"), ("1 command", "installs the whole server"), ("5 questions", "all at the start"), ("About 10 minutes", "for the CROW install in our test")],
               "Where you end up: your own TAK server with two devices on the map. Click any picture on this page to enlarge it.")

    need = g.part("need", "What you need") + need_table([
        ("A computer to be the server", "A 64-bit Intel or AMD PC, a mini PC, a Proxmox host or a cloud server. Two CPU cores or more. Rocky 9 needs a processor made in about the last 15 years."),
        ("Memory", "4 GB for the TAK server."),
        ("Disk", "40 GB is a good start. More if you will record video."),
        ("Internet", 'Needed during the install. No internet? <a href="#offline">Use the offline download</a>.'),
        ("A second computer", "Your normal Windows, Mac or Linux computer, to copy and paste commands and open the web console."),
        ("A domain name", "Optional. You can add one later."),
    ]) + '<p>Not sure whether to use Rocky or Ubuntu? Ubuntu is the system CROW is tested on most. Choose Rocky, Alma or RHEL if your organisation already uses them.</p>'

    where = g.part("where", "Choose where to run it") + f"""
<ul class="paths">
<li><a href="#proxmox"><span class="tag">Popular for home labs</span><strong>Proxmox virtual machine</strong><span>You already run Proxmox, or want several servers on one box.</span><em>Go to part {g.n("proxmox")}</em></a></li>
<li><a href="#pc"><span class="tag">Simplest hardware</span><strong>Spare PC or mini PC</strong><span>The whole computer becomes the TAK server. Everything already on its disk is erased.</span><em>Go to part {g.n("pc")}</em></a></li>
<li><a href="#cloud"><span class="tag">No hardware</span><strong>Cloud server</strong><span>Rent a small server with a public address.</span><em>Go to part {g.n("cloud")}</em></a></li>
</ul>
<h3 id="rocky-iso">The Rocky Linux installer</h3>
<p>For Proxmox or a spare PC you need the Rocky Linux 9 <b>Minimal</b> ISO. It is about 3 GB. This address always gives the newest version 9:</p>
""" + cmd("https://download.rockylinux.org/pub/rocky/9/isos/x86_64/Rocky-9-latest-x86_64-minimal.iso") + '<p class="small">Take version 9, not 10. CROW\'s installer checks, and stops on other versions.</p>'

    proxmox = g.part("proxmox", "Proxmox: create the virtual machine") + f"""
<p>No Proxmox yet? The Ubuntu guide shows <a href="{UBUNTU_PAGE}#proxmox-install">how to install it</a>.</p>
""" + note("The pictures show the Ubuntu file", "We took these Proxmox pictures for our Ubuntu guide. The steps are the same: wherever you see the Ubuntu ISO, use the Rocky one.") + cards([
        ("proxmox-iso-images-empty", "Proxmox local storage with the ISO Images page open", "Open ISO Images.", "Click the arrow next to your server's name, then <b>local</b>, then <b>ISO Images</b>."),
        ("proxmox-iso-download-from-url", "Proxmox Download from URL window", "Download the installer.", 'Click <b>Download from URL</b>, paste the <a href="#rocky-iso">Rocky address</a>, click <b>Query URL</b>, then <b>Download</b>.'),
        ("proxmox-create-general", "Proxmox Create VM General tab with the name crow-tak-server", "Create VM, General.", "Click <b>Create VM</b> at the top right and give it a name."),
        ("proxmox-create-os", "Proxmox Create VM OS tab with an ISO selected", "OS.", "Choose the Rocky ISO."),
        ("proxmox-create-system", "Proxmox Create VM System tab with Qemu Agent ticked", "System.", "Tick <b>Qemu Agent</b>. Leave the rest."),
        ("proxmox-create-disks", "Proxmox Create VM Disks tab with a 40 GiB disk", "Disks.", "Set <b>40</b> GiB, or more if you will record video. Tick <b>Discard</b> if the storage is an SSD."),
        ("proxmox-create-cpu-host", "Proxmox Create VM CPU tab with 2 cores and type host", "CPU.", "Set <b>2</b> cores and type <b>host</b>."),
        ("proxmox-create-memory", "Proxmox Create VM Memory tab with 4096 MiB", "Memory.", "Set <b>4096</b> MiB, which is 4 GB."),
        ("proxmox-create-confirm", "Proxmox Create VM Confirm tab listing the settings", "Network and Confirm.", "Keep the network as it is, check the list and click <b>Finish</b>."),
        ("proxmox-options-start-at-boot", "Proxmox VM options with Start at boot set to Yes", "Start at boot.", "Open the VM, then <b>Options</b>, and turn on <b>Start at boot</b>. Then open <b>Console</b> and click <b>Start Now</b>."),
    ]) + '<div id="vm">' + note("The CPU type matters on Rocky", "Rocky 9 won't start on the old types <code>kvm64</code> and <code>qemu64</code>. It stops with “CPU does not support x86-64-v2”. Proxmox's default, <code>x86-64-v2-AES</code>, is enough, and <b>host</b> is best.") + f"""</div>
<p><a href="#rocky"><strong>Continue with part {g.n("rocky")}, Install Rocky Linux</strong></a>.</p>"""

    pc = g.part("pc", "Spare PC or mini PC: make a USB stick") + f"""
<p>You need a USB stick of 8 GB or more. It gets erased, and so does the disk of the PC that becomes the server, so copy off anything you want to keep.</p>
<ol class="steps">
<li><strong>Download Rocky Linux</strong> on your normal computer: the <a href="#rocky-iso">Minimal ISO above</a>, or from <a href="https://rockylinux.org/download">rockylinux.org</a>.</li>
<li><strong>Write it to the USB stick</strong> with <a href="https://etcher.balena.io/">balenaEtcher</a>. Select the Rocky file, select the USB stick, and click <b>Flash</b>. Check that you picked the right drive.</li>
<li><strong>Connect the server PC</strong> to your router with a network cable if you can, plus a screen, keyboard and mouse for the install.</li>
<li><strong>Start it from the USB stick.</strong> Tap the boot menu key as it starts. It is usually <kbd>F12</kbd>, <kbd>F11</kbd>, <kbd>F10</kbd>, <kbd>F9</kbd>, <kbd>F8</kbd> or <kbd>Esc</kbd>.</li>
</ol>
<p><a href="#rocky"><strong>Continue with part {g.n("rocky")}, Install Rocky Linux</strong></a>.</p>"""

    cloud = g.part("cloud", "Cloud server") + f"""
<p>With a cloud server, the provider installs Rocky for you, so you skip part {g.n("rocky")}.</p>
<ol class="steps">
<li><strong>Create a server</strong> with <b>Rocky Linux 9</b> (or AlmaLinux 9 or RHEL 9), an Intel or AMD processor, 4 GB of memory and 40 GB of disk.</li>
<li><strong>Open the ports</strong> in the provider's firewall. The <a href="#ports">port list</a> is in part {g.n("outside")}. Keep port 22 open so you can sign in.</li>
<li><strong>Make a normal user if you were only given <code>root</code>.</strong> Sign in as root and run:</li>
</ol>
{cmd("useradd -m takadmin" + chr(10) + "passwd takadmin" + chr(10) + "usermod -aG wheel takadmin")}
<p>If you sign in with an SSH key instead of a password, give the new user the same key:</p>
{cmd("cp -r /root/.ssh /home/takadmin/" + chr(10) + "chown -R takadmin:takadmin /home/takadmin/.ssh" + chr(10) + "restorecon -R /home/takadmin/.ssh")}
<p>Keep the root window open. In a second window, check that <code>ssh takadmin@</code> with your server's address works. Only then close the first one.</p>
<p><a href="#update-linux"><strong>Continue with part {g.n("update-linux")}, Update Rocky</strong></a>.</p>"""

    rocky = g.part("rocky", "Install Rocky Linux", "about 10 minutes") + """
<p>Rocky's installer has a mouse. You visit a few screens from one summary page, in any order, and nothing is written to the disk until you click <b>Begin Installation</b>.</p>
""" + cards([
        ("rocky-boot-menu", "Rocky Linux 9.9 boot menu with Install Rocky Linux Minimal 9.9 selected", "Boot menu.", "Press the up arrow to choose <b>Install Rocky Linux</b>, then Enter. The option below it checks the USB stick first, which takes longer. Don't choose FIPS mode: ATAK can't enroll with a FIPS server."),
        ("rocky-language", "Rocky Linux installer language screen with English selected", "Language.", "Choose yours and click <b>Continue</b>."),
        ("rocky-summary-start", "Rocky Linux Installation Summary with three items marked in red", "Installation Summary.", "Red text marks what still needs you. Check <b>Keyboard</b> and <b>Time &amp; Date</b> too: the time zone is a guess."),
        ("rocky-disk", "Rocky Linux Installation Destination screen with a 40 GiB disk ticked", "Installation Destination.", "Your disk is already ticked. Keep <b>Automatic</b> and click <b>Done</b>. If the disk isn't empty, Rocky asks which space to free up: choose <b>Delete all</b>, then <b>Reclaim space</b>."),
    ]) + """
<h3 id="fixed-ip">Name and fixed address</h3>
<p>Phones save the server's address, so it must not change. Either reserve it in your router's settings, or set it here under <b>Network &amp; Host Name</b>:</p>
""" + cards([
        ("rocky-hostname", "Rocky Linux Network and Host Name screen with the host name crow", "Host name.", "The switch at the top right must be on. Type a name, such as <code>crow</code>, and click <b>Apply</b>."),
        ("rocky-fixed-address", "Rocky Linux IPv4 Settings: Manual, address 192.168.1.50, netmask 24, gateway 192.168.1.1", "Fixed address.", "Click <b>Configure</b>, open <b>IPv4 Settings</b> and set Method to <b>Manual</b>. Click <b>Add</b> and type your address, <code>24</code>, and your router's address as the gateway. For DNS use your router's address or <code>1.1.1.1</code>. Click <b>Save</b>, then <b>Done</b>."),
    ], 5) + """
<h3>Your account</h3>
""" + cards([
        ("rocky-user", "Rocky Linux Create User screen with Make this user administrator ticked", "User Creation.", "Type a user name; ours is <code>takadmin</code>. <b>Tick “Make this user administrator”.</b> Without it you can't install anything. Pick a strong password, write it down, and click <b>Done</b>. Leave the root account disabled."),
        ("rocky-summary-ready", "Rocky Linux Installation Summary with nothing left in red and Begin Installation ready", "Begin Installation.", "Nothing is red any more. Clicking <b>Begin Installation</b> erases the disk."),
        ("rocky-installing", "Rocky Linux installation progress", "Wait.", "Ours took about 8 minutes. It can sit on one line for a while."),
        ("rocky-complete", "Rocky Linux installation complete with the Reboot System button", "Reboot.", "Click <b>Reboot System</b> and remove the USB stick. On Proxmox, open <b>Hardware</b>, then <b>CD/DVD Drive</b>, and choose <b>Do not use any media</b>."),
    ], 7)

    login = g.part("login", "Log in from your own computer") + """
<p>First, log in once at the server itself with your username and password. Nothing shows while you type the password. That's normal.</p>
""" + cards([
        ("rocky-login", "Rocky Linux login prompt with a startup message printed after it", "Log in.", "A startup message can land on top of the prompt. Press Enter and <code>crow login:</code> comes back."),
        ("rocky-ip-address", "The command hostname -I printing 192.168.1.50 on Rocky Linux", "Find the address.", "Type the command below. Ours is <code>192.168.1.50</code>. Use yours wherever this guide says that."),
    ]) + cmd("hostname -I") + """
<p>Now go to your normal computer. Open <b>PowerShell</b> or <b>Terminal</b> on Windows, or <b>Terminal</b> on a Mac or Linux, and connect. Remote login is already on in Rocky:</p>
""" + cmd("ssh takadmin@192.168.1.50") + "<p>The first time, it asks whether you trust this server. Type <code>yes</code>, press Enter, then type your password. When you see <code>[takadmin@crow ~]$</code>, your typing goes to the server.</p>"

    update = g.part("update-linux", "Update Rocky and add tar", "a few minutes") + """
<p>Install the latest fixes first. <code>sudo</code> means “do this as the administrator”, and asks for your password.</p>
""" + cmd("sudo dnf upgrade -y") + fig("rocky-upgrade", "Rocky Linux downloading updates with dnf", "Rocky downloading its updates.") + """
<h3 id="tar">Add tar</h3>
<p>Rocky's Minimal install leaves out <code>tar</code>, the tool that unpacks downloads. Without it, the CROW installer stops with “tar: command not found”. Install it now:</p>
""" + cmd("sudo dnf install -y tar") + fig("rocky-install-tar", "Installing tar on Rocky Linux 9 with dnf", "It ends with Complete!") + """
<p>On Proxmox, also install the small helper that lets Proxmox see the VM's address and shut it down cleanly:</p>
""" + cmd("sudo dnf install -y qemu-guest-agent") + "<p>Then restart, wait a minute, and connect with <code>ssh</code> again:</p>" + cmd("sudo reboot") + """
<p class="small">Bigger disk? On disks over about 70 GB, Rocky's automatic layout puts the rest in a separate <code>/home</code>, and CROW lives outside it. <code>df -h</code> shows the sizes. For lots of video, choose <b>Custom</b> on the disk screen and give the space to <code>/</code>.</p>"""

    install = g.part("install", "Install the TAK server", "about 10 minutes") + f"""
<p>Copy this one command, paste it into the SSH window and press Enter. In PowerShell, paste with a right-click.</p>
{cmd(ROCKY_CMD)}
{fig("rocky-crow-install-command", "The one-line CROW TAK server install command on Rocky Linux", "Run it as your normal user. It asks for your password.")}
<p>It finds the latest release, checks the download, checks your server, and asks its questions straight away. After that it needs nothing from you. It adds the package repositories, installs the database, message system, video and web servers, and builds CROW.</p>
{fig("rocky-crow-installing", "The CROW installer adding package repositories on Rocky Linux", "The installer at work, after the questions.")}
{RAVEN_NOTE}
<p>If the connection drops or the install stops, run the same command again. It carries on from where it stopped.</p>"""

    questions = g.part("questions", "Every question explained") + """
<p>Setting this up at home? <b>Press Enter five times.</b> The capital letter in <code>[Y/n]</code> is what Enter chooses.</p>
<div class="table-wrap"><table class="qtable">
<tr><th scope="col">The installer asks about</th><th scope="col">What it means</th><th scope="col">Home or VPN</th><th scope="col">Public with a domain</th></tr>
<tr><th scope="row"><a href="#q-domain">Domain name</a></th><td>A name such as tak.example.com, with a trusted certificate</td><td><kbd>Enter</kbd></td><td>your domain</td></tr>
<tr><th scope="row"><a href="#q-map">Web map</a></th><td>A live map in the web console</td><td><b class="y">y</b></td><td><b class="y">y</b></td></tr>
<tr><th scope="row"><a href="#q-8088">Unencrypted port 8088</a></th><td>For radios that can't use certificates</td><td><b class="n">n</b></td><td><b class="n">n</b></td></tr>
<tr><th scope="row"><a href="#q-turnstile">Cloudflare Turnstile</a></th><td>An “are you human?” check on the login page</td><td><b class="n">n</b></td><td><b class="y">y</b> if you have keys</td></tr>
<tr><th scope="row"><a href="#q-fedhub">Federation Hub</a></th><td>Links your server to other TAK servers</td><td><b class="n">n</b></td><td><b class="n">n</b></td></tr>
</table></div>
""" + question(1, "q-domain", "Domain name",
        "A domain is a name such as <code>tak.example.com</code> that points to your server. With one, CROW gets a free trusted certificate from Let's Encrypt, the browser warning goes away, and ATAK can use Quick Connect.",
        "Press <b>Enter</b> for none. Phones connect by scanning a QR code instead.", "Type the name without <code>https://</code>, once it already points at the server and ports 80 and 443 are open.",
        "rocky-question-domain", "CROW installer on Rocky Linux asking for a domain name") \
    + question(2, "q-map", "Enable the web map?",
        "This adds a Map page to the web console, showing your team live. The map pictures come from public map services, so the browsers that open the page contact them. ATAK's own maps are not affected.",
        "<b>y</b>.", "<b>y</b>, or <b>n</b> if your users must never contact outside servers.",
        "rocky-question-map", "CROW installer on Rocky Linux asking whether to enable the web map") \
    + question(3, "q-8088", "Turn on the unencrypted device port 8088?",
        "Phones connect on port 8089, which is encrypted and checks each device's certificate. Port 8088 has neither. Anything that can reach it can put markers on everyone's map. It exists only for some radios and gateways.",
        "<b>n</b>, unless a radio's instructions say you need it.", "<b>n</b>. Never open it to the internet.",
        "rocky-question-8088", "CROW installer on Rocky Linux asking about the unencrypted device port 8088") \
    + question(4, "q-turnstile", "Add Cloudflare Turnstile to the login page?",
        "Turnstile is a free check from Cloudflare that stops robots guessing passwords on your login page. Answer yes and it asks for a <b>site key</b> and a <b>secret key</b> from your Cloudflare account.",
        "<b>n</b>. Strangers can't reach your login page anyway.", "<b>y</b> if you have the two keys ready, otherwise <b>n</b>.",
        "rocky-question-turnstile", "CROW installer on Rocky Linux asking about Cloudflare Turnstile") \
    + question(5, "q-fedhub", "Install Federation Hub too?",
        "Federation Hub shares chosen information with other organisations' TAK servers. It is a separate download from TAK.gov and needs an account there. One server on its own doesn't need it.",
        "<b>n</b>.", "<b>n</b>. You can add it later.",
        "rocky-question-federation-hub", "CROW installer on Rocky Linux asking whether to install Federation Hub", '<p>When you want it: <a href="#federation-hub">Federation Hub on Rocky</a>.</p>') \
    + "<p>Changed your mind later? This opens your answers in the <code>vi</code> text editor, then applies them:</p>" + cmd("sudo c4raven-setup --edit") + "<p>In <code>vi</code>, press <kbd>i</kbd> to start typing. When you're done, press <kbd>Esc</kbd>, type <code>:wq</code> and press Enter to save. <code>:q!</code> leaves without saving.</p>"

    finish = g.part("finish", "Check it worked") + "<p>At the end the installer tests itself. Every check should say <b>PASS</b>, followed by your server's address and the first username and password. The two <code>nginx: [warn]</code> lines are harmless.</p>" \
        + fig("rocky-crow-complete", "CROW installed on Rocky Linux: every check says PASS and the web address is https://192.168.1.50", "All checks passed. Your TAK server is running. The installer also opened the ports in Rocky's firewall and set up SELinux, so leave both switched on.")

    outside = swap(sh.s_outside(g), ("If a firewall is already running on the server, the installer opens the ports there.", "The installer opens them in Rocky's own firewall."))

    look = g.part("look-after", "Update, back up and secure it") + f"""
<h3 id="update">Update CROW</h3>
<p>Run the install command again. It installs a newer release when there is one, and otherwise brings the code up to date:</p>
{cmd(ROCKY_CMD)}
{fig("rocky-crow-update", "The CROW update finished on Rocky Linux, showing where it saved the backup", "It makes a backup first, updates, and checks the server. If it offers a newer updater, press Enter. If it asks about Federation Hub, press Enter to skip.")}
<h3 id="backup">Back up</h3>
<p>Between releases the update saves the database, your certificates and your settings in <code>~/backups</code>. You can make one at any time with <code>c4raven-update</code>. A backup on the same disk doesn't help if that disk dies, so copy it to your own computer. Run this on <em>your</em> computer, not the server:</p>
{cmd("scp -r takadmin@192.168.1.50:backups .")}
<p>Keep the copy private: it holds the server's keys. On Proxmox, also take a <b>Snapshot</b> before big changes.</p>
<h3 id="secure">Keep it safe</h3>
<ul class="ticks">
<li>Turn on 2FA for every administrator.</li>
<li>Give each person their own user, so you can remove one without touching the rest.</li>
<li>Lost phone? Open that user's <b>Certificates</b> and revoke it. The device is cut off straight away.</li>
<li>Don't turn off SELinux or the firewall. CROW works with both.</li>
<li>Run <code>sudo dnf upgrade -y</code> about once a month.</li>
</ul>
<p>After a restart or a power cut, CROW starts by itself. In our test the web console was back within a minute.</p>
<h3 id="federation-hub">Federation Hub on Rocky</h3>
<p>Put the Federation Hub <code>.rpm</code> (or its Docker <code>.zip</code>) from your TAK.gov account in <code>~/Downloads</code> on the server, then run:</p>
{cmd("bash /usr/local/lib/c4raven-updater/install-fedhub.sh")}
<p>More: <a href="/tak-server-federation.html">TAK server federation</a>.</p>"""

    offline = g.part("offline", "No internet on the server?") + f"""
<p>Download <a href="{SETUP}/releases/download/v{VERSION}/c4raven-server-offline_{VERSION}_el9_x86_64.tar">c4raven-server-offline_{VERSION}_el9_x86_64.tar</a> on another computer and copy it to the server. A Minimal install has no <code>tar</code>, so install that first: copy its <code>.rpm</code> from <code>Minimal/Packages/t</code> on the Rocky ISO, and run <code>sudo rpm -i tar-*.rpm</code>. Then:</p>
{cmd("tar -xf c4raven-server-offline_" + VERSION + "_el9_x86_64.tar" + chr(10) + "cd c4raven-server-offline_" + VERSION + "_el9_x86_64" + chr(10) + "sudo ./install.sh")}
<p>More in <a href="/offline-tak-server.html">Offline and air-gapped TAK server</a>.</p>
<h3>Without questions</h3>
<p>For scripted installs, give the answers up front:</p>
{cmd(ROCKY_CMD.replace("| bash", "| RAVEN_DOMAIN=tak.example.org bash -s -- --yes"))}
<h3 id="containers">Prefer a container?</h3>
<p>CROW also runs in Podman on Rocky 9: <a href="{PODMAN_PAGE}">TAK server in Podman</a>.</p>"""

    trouble = g.part("trouble", "Fix common problems") + f"""
<div class="table-wrap"><table>
<tr><th scope="col">Problem</th><th scope="col">What to do</th></tr>
<tr><th scope="row">“tar: command not found”</th><td>Run <code>sudo dnf install -y tar</code>, then the install command again.</td></tr>
<tr><th scope="row">“takadmin is not in the sudoers file”</th><td>“Make this user administrator” wasn't ticked. Sign in as root and run <code>usermod -aG wheel takadmin</code>, then sign in again. If root is disabled, reinstalling Rocky is quickest.</td></tr>
<tr><th scope="row">“CPU does not support x86-64-v2”</th><td>On Proxmox, set the VM's CPU type to <b>host</b>.</td></tr>
<tr><th scope="row">The install stopped</th><td>Read the last lines, fix what they name, then run the install command again.</td></tr>
<tr><th scope="row">The web page won't open</th><td>Type <code>https://</code> in front of the address, and go past the certificate warning.</td></tr>
<tr><th scope="row">You can't sign in, or see “502”</th><td>Run <code>sudo bash /usr/local/lib/c4raven-updater/diagnose-login.sh</code>. It looks for the cause, SELinux included.</td></tr>
<tr><th scope="row">ATAK won't connect</th><td>Is the phone on the same network or VPN? Did you pick the right server address for the QR code? From outside, port 8089 must be open.</td></tr>
<tr><th scope="row">Two users can't see each other</th><td>They need a group in common. Check them on the Groups page.</td></tr>
</table></div>
<p>Technical notes, such as what differs from Ubuntu: <a href="{SETUP}/blob/master/docs/rocky-el9.md">Rocky / Alma / RHEL 9</a> on GitHub.</p>
{HELP}"""

    end = tested("On 24 December 2026 we installed Rocky Linux 9.9 from its Minimal ISO onto an empty disk, then CROW 2.5.29 with the command above, on a virtual machine with 2 cores and 4 GB of memory. SELinux and the firewall stayed on. We signed in, added users, connected two simulated devices, ran the update, and restarted the server. The installer used our own copy of the release file instead of downloading it.",
                 "Not part of that test: moving to a newer version, AlmaLinux and RHEL, Rocky inside Proxmox, the USB stick, cloud providers, VPN, router and domain name steps, the offline download, Federation Hub and real phones. The web console pictures come from the same CROW version on Ubuntu.")
    return top + need + where + proxmox + pc + cloud + rocky + login + update + install + questions + finish + sh.s_first(g) + sh.s_users(g) + sh.s_devices(g) + outside + look + offline + trouble + sh.s_faq(g) + end + next_links(g)


# ---------------------------------------------------------------------------
# Docker and Podman: one body, two engines
# ---------------------------------------------------------------------------
CONTAINER_PORTS = """<div class="table-wrap"><table>
<tr><th scope="col">Port</th><th scope="col">Used for</th></tr>
<tr><td>80, 443</td><td>Web console</td></tr>
<tr><td>8089</td><td>ATAK, WinTAK and iTAK devices (TLS)</td></tr>
<tr><td>8443</td><td>Marti API: data packages and missions (client certificate)</td></tr>
<tr><td>8446</td><td>Certificate enrollment</td></tr>
<tr><td>8080</td><td>The QR code for connecting over a VPN or by IP address</td></tr>
<tr><td>8554, 8322, 1935, 1936</td><td>Video: RTSP, RTSPS, RTMP, RTMPS</td></tr>
<tr><td>8189/udp, 8890/udp</td><td>Video: WebRTC, SRT</td></tr>
<tr><td>8088</td><td>Unencrypted devices; only with <code>RAVEN_ENABLE_TCP_STREAMING_PORT=True</code></td></tr>
</table></div>"""


def container_body(g):
    docker = g.path == DOCKER_PAGE
    E, x = ("Docker", "docker") if docker else ("Podman", "podman")
    os_, os_page = ("Ubuntu Server", UBUNTU_PAGE) if docker else ("Rocky Linux 9", ROCKY_PAGE)
    folder = f"c4raven-server-container_{VERSION}_x86_64"   # in full: with two versions on disk a * matches both
    file = folder + ".tar"
    top = hero(g, f"To run a TAK server in {E}, set up {os_}, install {E}, download the CROW container and start it with one script. CROW is a free, open-source TAK server, and the whole server runs in one container. Then sign in from a browser and connect ATAK, iTAK or WinTAK. The container install asks no questions.",
               [("#linux", "Start from nothing"), ("#engine", "I already have Linux"), ("#start", f"I already have {E}")],
               [("Free", "No licence, no user limit"), ("1 container", "holds the whole server"), ("No questions", "settings are optional"), ("Under 3 minutes", "from the start command to the login page")],
               "Where you end up: your own TAK server with two devices on the map. Click any picture on this page to enlarge it.")

    need = g.part("need", "What you need, and is a container right for you?") + need_table([
        ("A 64-bit Intel or AMD computer", "A spare PC, a virtual machine or a cloud server, with two CPU cores."),
        ("Memory and disk", "4 GB of memory, and 40 GB of disk. In our test the system, the image and CROW used about 7 GB." if docker else "4 GB of memory and 40 GB of disk."),
        ("Internet", f"To install {E} and get the container file. The server itself runs without it."),
        ("A second computer", "Your normal computer, to paste commands and open the web console."),
    ]) + f"""
<div class="compare2">
<section><h3>Choose a container if</h3><p>You already run {E}, want to keep the TAK server separate from everything else on the machine, or like updates that swap the whole server at once.</p></section>
<section><h3>Choose <a href="{UBUNTU_PAGE}">Ubuntu</a> or <a href="{ROCKY_PAGE}">Rocky</a> instead if</h3><p>You want a trusted certificate for a domain name set up for you, or Federation Hub. Neither is in the container.</p></section>
</div>"""

    if docker:
        linux = g.part("linux", "Get Ubuntu Server ready", "about 30 minutes") + f"""
<p>Docker runs on Linux. If you don't have a Linux server yet, make one with our Ubuntu guide. It has a picture of every screen. Do these parts, then come back here:</p>
<ol class="steps">
<li><a href="{UBUNTU_PAGE}#where"><strong>Choose where to run it</strong></a>: a Proxmox virtual machine, a spare PC or a cloud server.</li>
<li><a href="{UBUNTU_PAGE}#ubuntu"><strong>Install Ubuntu Server</strong></a>.</li>
<li><a href="{UBUNTU_PAGE}#login"><strong>Log in from your own computer</strong></a>.</li>
<li><a href="{UBUNTU_PAGE}#whole-disk"><strong>Use the whole disk</strong></a>. Then stop: don't run that guide's TAK server install command.</li>
</ol>
""" + cards([
            ("proxmox-create-confirm", "Proxmox Create VM Confirm tab for a TAK server virtual machine", "A virtual machine or PC.", "2 cores, 4 GB of memory and 40 GB of disk."),
            ("ubuntu-openssh", "Ubuntu installer SSH screen with Install OpenSSH server ticked", "Tick OpenSSH.", "It lets you paste commands from your own computer."),
            ("ubuntu-snaps", "Ubuntu installer featured server snaps screen with nothing ticked", "Don't tick Docker here.", "Ubuntu's installer offers a <b>docker</b> snap. Leave it unticked. This guide installs Docker from Ubuntu's normal packages."),
            ("ssh-signed-in", "Signed in to the Ubuntu server over SSH", "Signed in.", "When you see this on your own computer, come back here."),
        ])
        engine = g.part("engine", "Install Docker", "a few minutes") + "<p>This updates Ubuntu, then installs Docker:</p>" \
            + cmd("sudo apt update && sudo apt full-upgrade -y && sudo apt install -y docker.io") \
            + fig("docker-install-command", "The command that updates Ubuntu and installs Docker", "<code>docker.io</code> is Ubuntu's own Docker package. Already have Docker from docker.com? Keep it and skip this.") \
            + "<p>Restart, wait a minute and connect again. Then check that Docker is there:</p>" + cmd("sudo reboot") + cmd("sudo docker --version; systemctl is-enabled docker") \
            + fig("docker-version", "Docker version 29.1.3, enabled at startup", "A version number, and <code>enabled</code>: Docker starts with the computer.")
    else:
        linux = g.part("linux", "Get Rocky Linux ready", "about 30 minutes") + f"""
<p>We use Rocky Linux 9 here, where Podman is the usual container tool. AlmaLinux 9 and RHEL 9 work the same way. No server yet? Make one with our Rocky guide. It has a picture of every screen. Do these parts, then come back here:</p>
<ol class="steps">
<li><a href="{ROCKY_PAGE}#where"><strong>Choose where to run it</strong></a>: a Proxmox virtual machine, a spare PC or a cloud server.</li>
<li><a href="{ROCKY_PAGE}#rocky"><strong>Install Rocky Linux</strong></a>.</li>
<li><a href="{ROCKY_PAGE}#login"><strong>Log in from your own computer</strong></a>.</li>
<li><a href="{ROCKY_PAGE}#update-linux"><strong>Update Rocky</strong></a>. Then stop: don't run that guide's TAK server install command.</li>
</ol>
""" + cards([
            ("proxmox-create-confirm", "Proxmox Create VM Confirm tab for a TAK server virtual machine", "A virtual machine or PC.", "2 cores, 4 GB of memory and 40 GB of disk."),
            ("rocky-user", "Rocky Linux Create User screen with Make this user administrator ticked", "Make your user an administrator.", "Tick <b>Make this user administrator</b>, or <code>sudo</code> won't work."),
        ])
        engine = g.part("engine", "Install Podman", "a minute") + "<p>Podman runs containers, like Docker. Rocky's Minimal install also lacks <code>tar</code>, which unpacks the download, so this installs both:</p>" \
            + cmd("sudo dnf install -y podman tar") + fig("podman-installed", "Podman and tar installed on Rocky Linux 9 with dnf", "It ends with Complete!") \
            + note("Always use sudo with this container", "CROW uses ports 80 and 443, and containers owned by the administrator can start with the computer. Podman without <code>sudo</code> (“rootless”) is not supported, and won't list this container: <code>podman ps</code> looks empty, <code>sudo podman ps</code> doesn't.")

    get = g.part("offline", "Download the CROW container") + f"""
<p>This is one file of about 535 MB with the whole server in it. On the server, run:</p>
{cmd(f"cd" + chr(10) + f"curl -fLO {SETUP}/releases/download/v{VERSION}/{file}")}
<p>Then unpack it and go into the folder:</p>
{cmd(f"tar -xf {file}" + chr(10) + f"cd {folder}")}
{note("No internet on the server?", f'Download the file on another computer from the <a href="{SETUP}/releases/latest">releases page</a>, copy it over with a USB stick or <code>scp</code>, and carry on from the unpacking step.')}
<details class="more" id="build"><summary>Build the image yourself instead</summary><p>You need internet and about 3 GB of free memory:</p>{cmd("git clone https://github.com/C4-Raven/c4raven-server-setup.git" + chr(10) + "cd c4raven-server-setup" + chr(10) + "sudo packaging/docker/build-server-image.sh" + chr(10) + "sudo packaging/docker/run-server.sh")}</details>"""

    start = g.part("start", "Start the TAK server", "2 to 3 minutes") + f"""
<p>One script loads the image and starts CROW. <a href="#settings">Optional settings</a> go in front of it, but you don't need any:</p>
{cmd("sudo ./run-server.sh c4raven-server-image.tar.gz")}
{fig(f"{x}-run-command", f"Unpacking the CROW container file and starting it with run-server.sh in {E}", "Unpack, open the folder, run the script.")}
<p>The first start takes the longest, because CROW creates its database, its certificates and its keys. Each server makes its own. None are in the file you downloaded.</p>
{fig(f"{x}-crow-running", f"CROW running in {E}: the script prints the web address https://192.168.1.50 and the first sign-in", "Done. The script prints your server's address and the first username and password.")}
<p>Check that it's healthy:</p>
{cmd(f"sudo {x} ps")}
{fig(f"{x}-ps", f"{x} ps showing the c4raven container up and healthy", "The container is called <code>c4raven</code>. We shortened the list for the picture; yours also shows the ports. It can say “starting” for the first few minutes.")}
{RAVEN_NOTE}"""

    settings = g.part("settings", "Optional settings") + f"""
<p>The Ubuntu and Rocky installers ask questions. The container uses safe answers instead: web map on, unencrypted port off. To change one, put it in front of the script, now or later. Your data stays, and settings you leave out keep their value.</p>
<div class="table-wrap"><table>
<tr><th scope="col">Setting</th><th scope="col">What it means</th><th scope="col">Without it</th></tr>
<tr><th scope="row"><code>RAVEN_MAP_ENABLE=False</code></th><td>Turns off the web map, for places where browsers must not contact public map services.</td><td>Map on</td></tr>
<tr><th scope="row"><code>RAVEN_ENABLE_TCP_STREAMING_PORT=True</code></th><td>Opens port 8088, for radios that can't use certificates. It has no encryption and no sign-in. Never open it to the internet.</td><td>Off</td></tr>
<tr><th scope="row"><code>RAVEN_DOMAIN=tak.example.com</code></th><td>Your server's domain name. The container doesn't get a trusted certificate by itself: <a href="#limits">see the limits</a>.</td><td>No domain</td></tr>
<tr><th scope="row"><code>RAVEN_PUBLIC_HOST=203.0.113.10</code></th><td>The address used for live video in the browser. First start only.</td><td>The server's own address</td></tr>
</table></div>
<p>For example, to turn off the map:</p>
{cmd("sudo RAVEN_MAP_ENABLE=False ./run-server.sh")}"""

    first = swap(sh.s_first(g), ("go to the address the installer printed", "go to the address the script printed"))
    devices = swap(sh.s_devices(g),
                   ("Check that the server address is the one phones will use, and press", "Check that the server address is your <em>server's</em> address, here <code>192.168.1.50</code>, not one the container uses for itself. Type it if you need to, and press"),
                   ("<p>With a domain, use <b>Quick Connect</b> instead: type the domain, username and password.</p>", ""))

    fw = "Docker opens these ports itself, <strong>even if Ubuntu's firewall (ufw) is on</strong>: Docker's rules come before ufw's. On a cloud server, use the provider's firewall to decide what the internet can reach." if docker \
        else "Podman opens these ports itself, <strong>past Rocky's own firewall</strong>, so they don't show up in <code>firewall-cmd --list-ports</code>. On a cloud server, use the provider's firewall to decide what the internet can reach."
    outside = g.part("outside", "Connect from anywhere") + f"""
<p>So far, devices connect on your own network. The simplest way to use the server from outside is a VPN such as WireGuard or Tailscale, on the server or your router and on each phone. Phones then act as if they were at home. When you make the QR code, type the address the server has <em>on the VPN</em>.</p>
<p>You can also open the server to the internet: forward the ports from your router, or open them at your cloud provider. The usual set is 443, 8089, 8443, 8446 and 8080. Use strong passwords, turn on 2FA and install updates quickly.</p>
<h3 id="ports">Ports</h3>
<p>{fw}</p>
{CONTAINER_PORTS}"""

    if docker:
        backup = cmd('cd\nsudo docker stop c4raven\nsudo docker run --rm -v c4raven-data:/data -v "$PWD":/backup --entrypoint tar localhost/c4raven-server:latest -czf /backup/crow-backup.tar.gz -C /data .\nsudo docker start c4raven') \
            + fig("docker-backup", "Backing up the CROW Docker volume to crow-backup.tar.gz", "Docker has no export command for volumes, so CROW's own image packs the files. Devices reconnect within a minute or so.")
        bfile = "crow-backup.tar.gz"
        restore = cmd('sudo docker volume create c4raven-data\nsudo docker run --rm -v c4raven-data:/data -v "$PWD":/backup --entrypoint tar localhost/c4raven-server:latest -xzf /backup/crow-backup.tar.gz -C /data')
        load = f"cd\nsudo docker load -i {folder}/c4raven-server-image.tar.gz"
    else:
        backup = cmd("cd\nsudo podman stop c4raven\nsudo podman volume export c4raven-data -o crow-backup.tar\nsudo podman start c4raven") \
            + fig("podman-backup", "Exporting the CROW Podman volume to crow-backup.tar", "The server is off for a few seconds. Devices reconnect within a minute or so.")
        bfile = "crow-backup.tar"
        restore = cmd("sudo podman volume create c4raven-data\nsudo podman volume import c4raven-data crow-backup.tar")
        load = f"cd\nsudo podman load -i {folder}/c4raven-server-image.tar.gz"
    look = g.part("data", "Update, back up and restore") + f"""
<p>Everything that matters is in one place, a volume called <code>c4raven-data</code>: the database, settings, certificates, uploads and recordings. The container itself can be replaced at any time.</p>
<h3 id="update">Update</h3>
<p>This page always shows the newest version. Do <a href="#offline">part {g.n("offline")}</a> again with the commands shown there, then run the same script from the new folder:</p>
{cmd("sudo ./run-server.sh c4raven-server-image.tar.gz")}
{fig("docker-upgrade", "run-server.sh backing up the CROW database and starting the new container", "It saves the database, replaces the container and keeps your data. Devices stay enrolled." + ("" if docker else " This picture is from Docker; Podman prints more lines while it loads."))}
<h3 id="backup">Back up</h3>
{backup}
<p>Copy the file to your own computer, and keep it private: it holds the server's keys. Run this on <em>your</em> computer:</p>
{cmd(f"scp takadmin@192.168.1.50:{bfile} .")}
<h3 id="restore">Restore</h3>
<p>On a new server, do parts {g.n("linux")} to {g.n("offline")} of this guide, but don't start CROW yet. Put the backup file in your home folder, load the image, and fill a new, empty volume from the backup:</p>
{cmd(load)}
{restore}
<p>Then start it from the container folder, this time without the file name:</p>
{cmd(f"cd {folder}" + chr(10) + "sudo ./run-server.sh")}
<p>Did you use port 8088? A restored server doesn't open it by itself, so put <code>RAVEN_ENABLE_TCP_STREAMING_PORT=True</code> in front of the script this time.</p>
{note("Never restore on top of a volume that is in use", f"On the same server, the old volume has to go first: <code>sudo {x} rm -f c4raven</code>, then <code>sudo {x} volume rm c4raven-data</code>. That deletes everything in it for good, so check that your backup file is safe first.", "warn")}
<h3 id="commands">Everyday commands</h3>
{cmd(f"sudo {x} logs --tail 50 c4raven" + chr(10) + f"sudo {x} restart c4raven" + chr(10) + f"sudo {x} stop c4raven" + chr(10) + f"sudo {x} start c4raven")}
<p>After a restart or a power cut, CROW starts by itself.{"" if docker else " In our test the web console was back 67 seconds after the reboot command."}</p>"""

    limits = g.part("limits", "Limits of the container") + f"""
<ul class="ticks">
<li><strong>No trusted certificate by itself.</strong> The web console uses CROW's own certificate, so browsers warn you, and ATAK connects with the QR code, not Quick Connect. For a public certificate, put a reverse proxy in front, or use the <a href="{UBUNTU_PAGE}">Ubuntu</a> install, which gets one for you.</li>
<li><strong>No Federation Hub.</strong> For <a href="/tak-server-federation.html">federation</a>, install CROW on <a href="{UBUNTU_PAGE}">Ubuntu</a> or <a href="{ROCKY_PAGE}">Rocky</a>.</li>
<li><strong>Intel and AMD only.</strong> There is no ARM image. Any 64-bit x86 processor works, so on Proxmox the CPU type doesn't matter to the container.</li>
</ul>
<h3 id="existing">Next to a TAK Server in containers</h3>
<p>Already run TAK Server from TAK.gov in Docker or Podman? A second image, <code>c4raven-tak</code>, adds CROW's web console and extras beside it. See <a href="{SETUP}/blob/master/docs/containers.md#crow-on-tak-server">CROW in containers</a>.</p>"""

    trouble = g.part("trouble", "Fix common problems") + f"""
<div class="table-wrap"><table>
<tr><th scope="col">Problem</th><th scope="col">What to do</th></tr>
<tr><th scope="row">“no working container engine”</th><td>{E} isn't installed or running, or <code>sudo</code> is missing in front of the script.</td></tr>
{"" if docker else '<tr><th scope="row">“tar: command not found”</th><td>Run <code>sudo dnf install -y tar</code>.</td></tr>'}
<tr><th scope="row">“address already in use”</th><td>Another program uses one of the ports, often a web server on 80 or 443. <code>sudo ss -ltnp</code> shows which. Stop it, then run the script again.</td></tr>
<tr><th scope="row">“did not answer within 5 minutes”</th><td>Look at the log: <code>sudo {x} logs --tail 50 c4raven</code>. Too little memory is a common cause.</td></tr>
<tr><th scope="row">The web page won't open</th><td>Type <code>https://</code> in front of the address, and go past the certificate warning.</td></tr>
<tr><th scope="row">ATAK won't connect</th><td>The QR code must hold the server's address, not the container's. Just started CROW? Give the device port a minute more than the web page.</td></tr>
<tr><th scope="row">Two users can't see each other</th><td>They need a group in common. Check them on the Groups page.</td></tr>
</table></div>
{HELP}"""

    if docker:
        end = tested("On 24 December 2026 we ran CROW 2.5.29 in Docker 29.1.3 on Ubuntu Server 26.04, on a virtual machine with 2 cores and 4 GB of memory. We signed in, added users, connected two simulated devices, ran the update script, made a backup, deleted the volume, restored it, and restarted the server.",
                     "Not part of that test: building the image, the download command (we used our own copy of the same file), moving to a newer version, a domain name, a reverse proxy, VPN, cloud servers and real phones. We used Ubuntu's ready-made cloud image, so the Ubuntu installer pictures come from our Ubuntu guide, as do the web console pictures.")
    else:
        end = tested("On 24 December 2026 we ran CROW 2.5.29 in Podman 5.8 on Rocky Linux 9.9, on a virtual machine with 2 cores and 4 GB of memory, with SELinux and the firewall on. We signed in, added users, connected two simulated devices, changed the map and port 8088 settings, made a backup, deleted the volume, restored it, and restarted the server.",
                     "Not part of that test: AlmaLinux and RHEL, building the image, the download command (we used our own copy of the same file), moving to a newer version, a domain name, a reverse proxy, VPN, cloud servers and real phones. The web console pictures come from the same CROW version on Ubuntu.")
    return top + need + linux + engine + get + start + settings + first + sh.s_users(g) + devices + outside + look + limits + trouble + sh.s_faq(g) + end + next_links(g)


# ---------------------------------------------------------------------------
# The guides
# ---------------------------------------------------------------------------
SIGNIN = [
    ("Sign in and change the password", "first-login", "Open https:// and the server's address in a browser, sign in as Admin with the password password, and set your own password.", "crow-login"),
    ("Add a group and users", "users", "Add a group with Auto-join new users switched on, then add a user for each person.", "crow-add-user"),
    ("Connect ATAK, iTAK or WinTAK", "devices", "Choose Enroll device from the user's menu. ATAK scans the QR code; iTAK and WinTAK import the connection package.", "crow-enroll-steps"),
]

ROCKY = Guide(
    path=ROCKY_PAGE, name="Rocky Linux", tag="Also Alma and RHEL 9", blurb="For places that already use the Red Hat family.",
    short="TAK server on Rocky Linux / RHEL 9",
    title="TAK server on Rocky Linux, AlmaLinux and RHEL 9: full guide",
    description="Self-host a free TAK server on Rocky Linux 9, AlmaLinux 9 or RHEL 9: install Rocky, run one command, connect ATAK. Every screen and question shown.",
    h1="How to install a TAK server on Rocky Linux 9",
    parts=[("need", "What you need"), ("where", "Choose where to run it"), ("proxmox", "Proxmox: create the VM"), ("pc", "Spare PC: make a USB stick"),
           ("cloud", "Cloud server"), ("rocky", "Install Rocky Linux"), ("login", "Log in from your computer"), ("update-linux", "Update Rocky, add tar"),
           ("install", "Install the TAK server"), ("questions", "Every question explained"), ("finish", "Check it worked"), ("first-login", "First sign-in"),
           ("users", "Add a group and users"), ("devices", "Connect phones and PCs"), ("outside", "Connect from anywhere"), ("look-after", "Update, back up, secure"),
           ("offline", "No internet"), ("trouble", "Fix common problems")],
    faq=[("Does the TAK server run on RHEL 9 and AlmaLinux 9?",
          "Yes. CROW installs on Rocky Linux 9, AlmaLinux 9 and RHEL 9 on 64-bit Intel and AMD computers with the same command. Each release is checked on Rocky Linux 9. Ubuntu is the platform it is tested on most."),
         ("Does CROW run on Rocky Linux 10?", "Not yet. The installer is for version 9 and stops on other versions."),
         ("Do I have to turn off SELinux for a TAK server?", "No. The CROW installer sets SELinux up, and we tested it with SELinux enforcing and the firewall on."),
         ("Why does the installer say tar: command not found?", "Rocky's Minimal install doesn't include tar. Run sudo dnf install -y tar, then run the CROW install command again."),
         ("Should I use Rocky Linux or Ubuntu for a TAK server?", "Both run the same CROW server. Ubuntu is tested the most, so it is the easier choice if you have no preference. Rocky suits organisations that already use the Red Hat family.")],
    body=rocky_body,
    howto=("A 64-bit Intel or AMD computer, Proxmox virtual machine or cloud server with 4 GB of memory and 40 GB of disk", ["Rocky Linux 9", "CROW TAK server"], [
        ("Install Rocky Linux 9", "rocky", "Start from the Rocky Linux 9 Minimal installer, choose the disk, set a host name, and create a user with Make this user administrator ticked.", "rocky-summary-ready"),
        ("Update Rocky and add tar", "update-linux", "Run sudo dnf upgrade -y, then sudo dnf install -y tar.", "rocky-install-tar"),
        ("Install the TAK server", "install", f"As your normal user, run: {ROCKY_CMD}", "rocky-crow-install-command"),
        ("Answer the five questions", "questions", "For a home or VPN server press Enter five times: no domain, web map on, port 8088 off, no Turnstile, no Federation Hub.", "rocky-question-federation-hub"),
    ] + SIGNIN))


def container_guide(E, x, path, tag, blurb, os_, faq, prep, engine_step):
    return Guide(
        path=path, name=E, tag=tag, blurb=blurb, short=f"TAK server in {E}",
        title=f"TAK server in {E}: full self-hosted install guide",
        description=f"Run a free, self-hosted TAK server in {E}: install {E}, start the CROW container, connect ATAK, then back up, update and restore. Every step shown.",
        h1=f"How to run a TAK server in {E}",
        parts=[("need", "What you need"), ("linux", prep), ("engine", f"Install {E}"), ("offline", "Download the container"), ("start", "Start the TAK server"),
               ("settings", "Optional settings"), ("first-login", "First sign-in"), ("users", "Add a group and users"), ("devices", "Connect phones and PCs"),
               ("outside", "Connect from anywhere"), ("data", "Update, back up, restore"), ("limits", "Limits"), ("trouble", "Fix common problems")],
        faq=faq, body=container_body,
        howto=("A 64-bit Intel or AMD computer or virtual machine with 4 GB of memory and 40 GB of disk", [os_, E, "CROW TAK server"], [
            engine_step,
            ("Download the CROW container", "offline", "Download c4raven-server-container for x86_64 from the releases page, unpack it with tar and open its folder.", f"{x}-run-command"),
            ("Start the TAK server", "start", "Run: sudo ./run-server.sh c4raven-server-image.tar.gz. It prints the web address when the server is ready.", f"{x}-crow-running"),
        ] + SIGNIN))


DOCKER = container_guide(
    "Docker", "docker", DOCKER_PAGE, "One container", "For people who already use Docker. No questions asked.", "Ubuntu Server 26.04",
    [("Is there a Docker image for a free TAK server?", "Yes. CROW has one container image with the whole server in it. You download it as a file from the releases page and start it with the script inside."),
     ("Do I need Docker Compose?", "No. The whole server is one container, and the run-server.sh script starts it."),
     ("How do I upgrade the CROW container?", "Download the new version's file, unpack it and run run-server.sh again. It saves the database, replaces the container and keeps your data, so devices stay enrolled."),
     ("How do I back up a TAK server in Docker?", "Stop the container, pack the c4raven-data volume into a file, and start the container again. The guide has the exact commands, and how to restore."),
     ("Does it run in Docker Desktop on Windows or Mac?", "That is untested. Use a Linux server or a Linux virtual machine.")],
    "Get Ubuntu ready", ("Install Docker", "engine", "On Ubuntu Server, run: sudo apt update && sudo apt full-upgrade -y && sudo apt install -y docker.io", "docker-version"))

PODMAN = container_guide(
    "Podman", "podman", PODMAN_PAGE, "One container", "The container tool of Rocky, Alma and RHEL.", "Rocky Linux 9",
    [("Can I run a TAK server in Podman?", "Yes. CROW runs as one container in Podman. We tested it with Podman 5.8 on Rocky Linux 9.9 with SELinux on."),
     ("Does CROW support rootless Podman?", "No. Run the script with sudo, because CROW uses ports 80 and 443 and the administrator's containers can start with the computer."),
     ("Does the container start again after a reboot?", "Yes. The script switches on podman-restart, which starts CROW with the computer."),
     ("Should I use Docker or Podman for a TAK server?", "Use the one you already know. The image and the script are the same. Podman comes with Rocky, Alma and RHEL; Docker is more common on Ubuntu."),
     ("Do I need podman-compose?", "No. The whole server is one container, and the run-server.sh script starts it.")],
    "Get Rocky ready", ("Install Podman", "engine", "On Rocky Linux 9, run: sudo dnf install -y podman tar", "podman-installed"))

sh.GUIDES += [ROCKY, DOCKER, PODMAN]
