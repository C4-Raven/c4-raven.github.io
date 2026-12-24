"""The full "How to self-host a TAK server" guide: /self-host-tak-server.html

Screenshots are from 24 December 2026: Ubuntu Server 26.04.1 and CROW 2.5.29 on
a plain test VM, and a separate Proxmox VE 9.3 install that got as far as the
Ubuntu boot menu. The "How we tested this guide" box lists what was not tested;
keep it true when a step changes. Images are in /img/self-host/ (NAME.webp full
size, NAME-s.webp 800 px wide).
"""
import html

BASE = "https://c4-raven.github.io"
PATH = "/self-host-tak-server.html"
GITHUB = "https://github.com/C4-Raven"
SETUP = f"{GITHUB}/c4raven-server-setup"
DISCORD = "https://discord.gg/CxwzMQChP3"
INSTALL_CMD = "curl -fsSL https://raw.githubusercontent.com/C4-Raven/c4raven-server-setup/master/install.sh | bash"

e = html.escape


def _img(name, alt, sizes, eager=False):
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<a class="zoom" href="/img/self-host/{name}.webp"><img src="/img/self-host/{name}-s.webp" '
            f'srcset="/img/self-host/{name}-s.webp 800w, /img/self-host/{name}.webp 2400w" sizes="{sizes}" '
            f'alt="{e(alt, quote=True)}" width="1600" height="900" {load}></a>')


def fig(name, alt, caption="", eager=False):
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    return f'<figure class="shot">{_img(name, alt, "(max-width: 900px) 94vw, 860px", eager)}{cap}</figure>'


def cards(items, start=1):
    """items: (image, alt, title, text). Numbered screenshot cards, two across."""
    li = "".join(f'<li><figure>{_img(n, alt, "(max-width: 700px) 94vw, 420px")}<figcaption><strong>{title}</strong> {text}</figcaption></figure></li>'
                 for n, alt, title, text in items)
    return f'<ol class="shots" start="{start}" style="counter-reset:shot {start - 1}">{li}</ol>'


def cmd(text):
    return f'<div class="cmd"><pre><code>{e(text)}</code></pre></div>'


def note(title, text, kind=""):
    return f'<div class="callout {kind}"><p class="callout-title">{title}</p><p>{text}</p></div>'


class Guide:
    """One install guide. `parts` is the table of contents: (section id, short name).
    Part numbers are counted from it, so sections can be added or moved freely."""
    def __init__(self, path, name, tag, blurb, short, title, description, h1, parts, faq, body, howto,
                 og=None):
        self.path, self.name, self.tag, self.blurb = path, name, tag, blurb
        self.short, self.title, self.description, self.h1 = short, title, description, h1
        self.parts, self.faq, self.body, self.howto = parts, faq, body, howto
        self.og = og or "/img/self-host/og.jpg"
        self.topic = {"path": path, "short": short, "title": title, "description": description, "h1": h1, "faq": faq}

    def n(self, id_):
        return [i for i, _ in self.parts].index(id_) + 1

    def part(self, id_, title, minutes=""):
        t = f' <span class="mins">{minutes}</span>' if minutes else ""
        return f'<h2 id="{id_}" class="part"><span class="num">{self.n(id_)}</span><span>{title}{t}</span></h2>'


def chooser(g):
    """The "which install" cards at the top of every guide."""
    li = "".join(f'<li><a href="{x.path}"{" aria-current=" + chr(34) + "page" + chr(34) if x is g else ""}><span class="tag">{x.tag}</span><strong>{x.name}</strong><span>{x.blurb}</span></a></li>' for x in GUIDES)
    return f'<nav class="chooser" aria-label="Choose an install guide"><p class="chooser-title">Which install do you want?</p><ul>{li}</ul></nav>'


def question(n, id_, q, means, home, public, shot, alt, more=""):
    return f"""<section class="q" id="{id_}">
<h3><span class="qn">Question {n}</span> {q}</h3>
<p>{means}</p>
<dl class="answers"><div><dt>At home or over a VPN</dt><dd>{home}</dd></div><div><dt>Public server with a domain</dt><dd>{public}</dd></div></dl>
{fig(shot, alt)}
{more}</section>"""


UBUNTU_PARTS = [
    ("need", "What you need"),
    ("where", "Choose where to run it"),
    ("proxmox", "Proxmox: create the VM"),
    ("pc", "Spare PC: make a USB stick"),
    ("cloud", "Cloud server"),
    ("ubuntu", "Install Ubuntu Server"),
    ("login", "Log in from your computer"),
    ("update-linux", "Update Ubuntu"),
    ("install", "Install the TAK server"),
    ("questions", "Every question explained"),
    ("finish", "Check it worked"),
    ("first-login", "First sign-in"),
    ("users", "Add a group and users"),
    ("devices", "Connect phones and PCs"),
    ("outside", "Connect from anywhere"),
    ("look-after", "Update, back up, secure"),
    ("trouble", "Fix common problems"),
]

UBUNTU_FAQ = [
    ("Is it free to self-host a TAK server?",
     "Yes. CROW is free, open-source software (GPL-3.0-or-later) with no user limit, and Ubuntu Server is free too. You pay only for the computer or cloud server it runs on, its power and, if you want one, a domain name."),
    ("How long does it take to set up a TAK server?",
     "In our test on a small virtual machine, installing Ubuntu took under 20 minutes and installing CROW took about 10 minutes. Most of that is waiting. Allow an evening if you have never installed Linux before."),
    ("Do I need a TAK.gov account to run a TAK server?",
     "Not for CROW. You only need a TAK.gov account if you want to add Federation Hub, which links your server to other TAK servers and is downloaded from TAK.gov."),
    ("Do I need a domain name or a static IP address?",
     "No. Without a domain, ATAK connects by scanning a QR code that holds the server's IP address. The server should keep the same address on your own network. A domain name lets ATAK use Quick Connect and removes the browser warning."),
    ("Can I run a TAK server at home?",
     "Yes. A spare PC, a mini PC or a virtual machine on Proxmox is enough. Use a VPN so phones can reach it when they are away from home, and you don't have to open the TAK server's ports on your router."),
    ("Can I run it on Windows or a Raspberry Pi?",
     "CROW runs on Linux, so on Windows run Ubuntu in a virtual machine. It is built for 64-bit Intel and AMD computers. Raspberry Pi and other ARM computers are untested."),
    ("How much memory does a TAK server need?",
     "4 GB is recommended for CROW, with at least 20 GB of free disk. Recorded video needs much more disk."),
]


def s_proxmox(g):
    return g.part("proxmox", "Proxmox: create the virtual machine") + f"""
<p>These screens are from Proxmox VE 9.3. If you don't have Proxmox yet, open <a href="#proxmox-install">how to install it</a> just below.</p>
<h3 id="proxmox-iso">Get the Ubuntu installer into Proxmox</h3>
<details class="more" id="proxmox-install"><summary>I don't have Proxmox yet: how to install it</summary>
<p>Download the Proxmox VE ISO from <a href="https://www.proxmox.com/en/downloads">proxmox.com</a>, write it to a USB stick (the same way as in <a href="#pc">part {g.n("pc")}</a>), and start the computer from it. It erases the disk you choose.</p>
""" + cards([
        ("proxmox-installer-boot-menu", "Proxmox VE installer boot menu", "Boot menu.", "Choose <b>Install Proxmox VE (Graphical)</b>."),
        ("proxmox-installer-licence", "Proxmox VE installer licence screen", "Licence.", "Read it and click <b>I agree</b> if you accept."),
        ("proxmox-installer-disk", "Proxmox VE installer disk selection", "Disk.", "Choose the disk. Everything on it is erased."),
        ("proxmox-installer-location", "Proxmox VE installer country and time zone screen", "Location.", "Pick your country, then check the time zone. It can guess wrong."),
        ("proxmox-installer-password", "Proxmox VE installer password and email screen", "Password.", "This is the <code>root</code> password for the web page. Write it down."),
        ("proxmox-installer-network", "Proxmox VE installer network screen with address 192.168.1.10", "Network.", "Give it a fixed address on your network that nothing else uses."),
        ("proxmox-installer-summary", "Proxmox VE installer summary screen", "Summary.", "Check it and click <b>Install</b>."),
        ("proxmox-installer-finished", "Proxmox VE installer finished screen with the web address", "Done.", "Remove the USB stick, reboot, and open the address it shows from your own computer."),
    ]) + "</details>" + cards([
        ("proxmox-login", "Proxmox VE login window with user name root", "Sign in.", "Open <code>https://your-proxmox-address:8006</code>. The user is <code>root</code>, with the password you set when you installed Proxmox."),
        ("proxmox-no-subscription-notice", "Proxmox No valid subscription message", "“No valid subscription”.", "This is normal on the free version. Click <b>OK</b>."),
        ("proxmox-iso-images-empty", "Proxmox local storage with the ISO Images page open", "Open ISO Images.", "Click the arrow next to your server's name, then <b>local</b>, then <b>ISO Images</b>."),
        ("proxmox-iso-download-from-url", "Proxmox Download from URL window with the Ubuntu Server 26.04.1 address", "Download from URL.", "Click <b>Download from URL</b>, paste the address below, click <b>Query URL</b>, then <b>Download</b>. The checksum shown here is optional: tick <b>Advanced</b> to add it."),
        ("proxmox-iso-upload", "Proxmox Upload window with the Ubuntu ISO file selected", "Or upload it.", "If you already downloaded Ubuntu to your computer, use <b>Upload</b> instead."),
        ("proxmox-iso-in-list", "The Ubuntu Server ISO in the Proxmox ISO Images list", "It's in the list.", "The Ubuntu installer is ready to use."),
    ]) + cmd("https://releases.ubuntu.com/26.04/ubuntu-26.04.1-live-server-amd64.iso") + """
<p class="small">Not found? A newer version has replaced it. Copy the current <code>live-server-amd64.iso</code> link from <a href="https://releases.ubuntu.com/26.04/">releases.ubuntu.com/26.04</a>.</p>
<h3 id="proxmox-vm">Create the VM</h3>
<p>Click the blue <b>Create VM</b> button at the top right, and work through the tabs with <b>Next</b>.</p>
""" + cards([
        ("proxmox-create-general", "Proxmox Create VM General tab with the name crow-tak-server", "General.", "Give it a name, such as <code>crow-tak-server</code>. The VM ID is filled in for you."),
        ("proxmox-create-os", "Proxmox Create VM OS tab with the Ubuntu ISO selected", "OS.", "Choose the Ubuntu ISO. The box is red until you do."),
        ("proxmox-create-system", "Proxmox Create VM System tab with Qemu Agent ticked", "System.", "Tick <b>Qemu Agent</b>. Leave the rest."),
        ("proxmox-create-disks", "Proxmox Create VM Disks tab with a 40 GiB disk", "Disks.", "Set the size to <b>40</b> GiB, or more if you will record video. Tick <b>Discard</b> if the storage is an SSD."),
        ("proxmox-create-cpu-host", "Proxmox Create VM CPU tab with 2 cores and type host", "CPU.", "Set <b>2</b> cores and type <b>host</b>. Type the word in the box to find it."),
        ("proxmox-create-memory", "Proxmox Create VM Memory tab with 4096 MiB", "Memory.", "Set <b>4096</b> MiB, which is 4 GB."),
        ("proxmox-create-network", "Proxmox Create VM Network tab using bridge vmbr0", "Network.", "Keep <b>vmbr0</b>. The VM gets its own address on your network, like any other computer."),
        ("proxmox-create-confirm", "Proxmox Create VM Confirm tab listing the settings", "Confirm.", "Check the list and click <b>Finish</b>."),
    ]) + note("Why CPU type “host”?", "The default type, <code>x86-64-v2-AES</code>, hides some of your processor's features from the VM, including AVX. <b>host</b> passes them all through. It matters if you add Federation Hub later: with AVX it uses the current MongoDB 8 database, and without it the older MongoDB 4.4. The one drawback is moving the running VM to a Proxmox server with a different processor.") + """
<h3 id="proxmox-start">Start it</h3>
""" + cards([
        ("proxmox-options-start-at-boot", "Proxmox VM options with Start at boot set to Yes", "Start at boot.", "Open the VM, then <b>Options</b>, double-click <b>Start at boot</b> and tick it. Your TAK server then comes back after a power cut."),
        ("proxmox-vm-hardware", "Proxmox VM hardware list: 4 GB memory, 2 processors, 40 GB disk", "Check the hardware.", "It should look like this."),
        ("proxmox-console-start-now", "Proxmox console of the new VM with the Start Now button", "Open the console.", "Click <b>Console</b>, then <b>Start Now</b>."),
        ("proxmox-console-ubuntu-boot-menu", "Ubuntu boot menu in the Proxmox console with Try or Install Ubuntu Server selected", "Boot menu.", "Choose <b>Try or Install Ubuntu Server</b> and press Enter."),
    ]) + """
<p>The Ubuntu installer opens in the console. <a href="#ubuntu"><strong>Continue with part """ + str(g.n("ubuntu")) + """, Install Ubuntu Server</strong></a>.</p>
"""


def s_pc(g):
    return g.part("pc", "Spare PC or mini PC: make a USB stick") + f"""
<p>You need a USB stick of 8 GB or more. It gets erased, and so does the disk of the PC that becomes the server, so copy off anything you want to keep.</p>
""" + cards([
        ("ubuntu-download-page", "The Get Ubuntu Server download page", "Download Ubuntu Server.", 'On your normal computer, open <a href="https://ubuntu.com/download/server">ubuntu.com/download/server</a> and click <b>Download</b>. Choose the Intel or AMD 64-bit version. It is about 3 GB.'),
        ("etcher", "The balenaEtcher website, with Select Image, Select Drive and Flash steps", "Write it to the USB stick.", 'Install <a href="https://etcher.balena.io/">balenaEtcher</a> (Windows, Mac or Linux). Select the Ubuntu file, select the USB stick, and click <b>Flash</b>. Check that you picked the right drive.'),
    ]) + """
<ol class="steps" start="3">
<li><strong>Connect the server PC</strong> to your router with a network cable if you can, plus a screen and keyboard for the install.</li>
<li><strong>Plug in the USB stick and turn the PC on.</strong> Tap the boot menu key as it starts. It is usually <kbd>F12</kbd>, <kbd>F11</kbd>, <kbd>F10</kbd>, <kbd>F9</kbd>, <kbd>F8</kbd> or <kbd>Esc</kbd>, depending on the maker.</li>
<li><strong>Choose the USB stick</strong> in the menu, then <b>Try or Install Ubuntu Server</b>.</li>
</ol>
<p><a href="#ubuntu"><strong>Continue with part """ + str(g.n("ubuntu")) + """, Install Ubuntu Server</strong></a>.</p>"""


def s_cloud(g):
    return g.part("cloud", "Cloud server") + f"""
<p>With a cloud server, the provider installs Ubuntu for you, so you skip part {g.n("ubuntu")}.</p>
<ol class="steps">
<li><strong>Create a server</strong> with <b>Ubuntu 26.04</b> or <b>24.04</b>, an Intel or AMD processor (not ARM), 4 GB of memory and 40 GB of disk.</li>
<li><strong>Open the ports</strong> in the provider's firewall. The <a href="#ports">port list</a> is in part {g.n("outside")}. Keep port 22 open so you can sign in.</li>
<li><strong>Make a normal user if you were only given <code>root</code>.</strong> The CROW installer refuses to run as root. Sign in as root and run:</li>
</ol>
{cmd("adduser takadmin" + chr(10) + "usermod -aG sudo takadmin")}
<p>If you sign in to the server with an SSH key instead of a password, give the new user the same key:</p>
{cmd("cp -r /root/.ssh /home/takadmin/" + chr(10) + "chown -R takadmin:takadmin /home/takadmin/.ssh")}
<p>Keep the root window open. In a second window, check that <code>ssh takadmin@</code> with your server's address works. Only then close the first one.</p>
<p><a href="#update-linux"><strong>Continue with part {g.n("update-linux")}, Update Ubuntu</strong></a>.</p>"""


def s_first(g):
    return g.part("first-login", "First sign-in") + """
<p>On your computer, open a browser and go to the address the installer printed. Type the <code>https://</code> too.</p>
""" + cards([
        ("browser-certificate-warning", "Chrome warning Your connection is not private for 192.168.1.50", "A warning is expected.", "Without a domain, your server made its own certificate, and browsers don't know it. On your own network, at the address you just set up, it's safe to go on. Click <b>Advanced</b>."),
        ("browser-certificate-proceed", "Chrome certificate warning with the Proceed link shown", "Proceed.", "Click <b>Proceed to 192.168.1.50 (unsafe)</b>. Other browsers word it differently. With a domain, you won't see this."),
        ("crow-login", "CROW login page with the username Admin", "Sign in.", "Username <code>Admin</code>, password <code>password</code>."),
        ("crow-change-password", "CROW Change Password page", "Set your own password.", "CROW insists on it straight away. The first box is the old password. Use at least 9 characters."),
    ]) + fig("crow-dashboard", "CROW dashboard showing processor, memory, disk, network and message traffic for a self-hosted TAK server", "The dashboard, here after two devices connected: the server's health at the top, messages from devices below.") + note("Turn on two-factor sign-in", "Click <b>2FA</b> at the top right and choose the authenticator app option. Then a stolen password isn't enough to get in. Do this for every administrator, above all if your server is on the internet.") + fig("crow-two-factor", "CROW two-factor authentication page")


def s_users(g):
    return g.part("users", "Add a group and your users") + """
<p>People only see each other if they share a group, so make the group first.</p>
""" + cards([
        ("crow-add-group", "CROW Add Group window with the name Team and Auto-join new users switched on", "Add a group.", "Open <b>Groups</b>, then <b>Add Group</b>. Name it <code>Team</code> and switch on <b>Auto-join new users</b>, so everyone you add next is in it."),
        ("crow-add-user", "CROW Add User window with the username alpha1", "Add a user.", "Open <b>Users</b>, then <b>Add User</b>. Make one for each person, not one shared by all. Leave the role as <b>User</b>."),
        ("crow-users", "CROW Users page listing Admin, alpha1 and bravo1", "Your users.", "Everyone you add is listed here. Turn off <b>Active</b> to block someone."),
        ("crow-user-menu", "CROW user menu with Enroll device, Certificates and Send file", "The user menu.", "Click the three dots at the end of a row. <b>Enroll device</b> is what you need next."),
    ]) + """<p>Give each person their username and password, and ask them to sign in to the web console once to set their own password.</p>"""


def s_devices(g):
    return g.part("devices", "Connect phones and PCs") + f"""
<p>In the user menu, choose <b>Enroll device</b>, then <b>Connect over VPN / IP</b>. Check that the server address is the one phones will use, and press <b>Generate</b>.</p>
{fig("crow-enroll-steps", "CROW enroll window with a QR code and steps for ATAK, iTAK and WinTAK", "We blurred the code. It works like a password, so send it only to the person it's for.")}
<div class="apps">
<section><h3>ATAK (Android)</h3><p>Be on the same network or VPN as the server. Scan the code with ATAK 5.1 or later and confirm the import. Enter the username and password once. ATAK then connects by itself.</p><p>With a domain, use <b>Quick Connect</b> instead: type the domain, username and password.</p></section>
<section><h3>iTAK (iPhone, iPad)</h3><p>Click <b>Download connection package</b>, send the file to the iPhone, and open it in iTAK with <b>Upload Server Package</b>.</p></section>
<section><h3>WinTAK (Windows)</h3><p>Download the same connection package on the PC and import it in WinTAK as a data package.</p></section>
</div>
<p>More detail for each app: <a href="/connect-atak-itak-wintak.html">Connect ATAK, iTAK and WinTAK</a>.</p>
<h3>See them arrive</h3>
{fig("crow-connected-devices", "CROW EUDs page showing BRAVO 1 and ALPHA 1 connected", "The EUDs page lists every device. EUD means “end user device”: a phone, tablet or PC running TAK. We used two simulated devices for this picture.")}
<p>Connect two devices with two different users. When each shows on the other's map, your TAK server works.</p>"""


def s_outside(g):
    from seo_pages import PORTS_TABLE
    return g.part("outside", "Connect from anywhere") + f"""
<p>So far, devices connect on your own network. To use the server from outside, choose one of these.</p>
<div class="compare2">
<section><h3>A VPN <span class="tag">Safest for home</span></h3><p>Set up a VPN such as WireGuard or Tailscale on your server or router, and on each phone. Phones then act as if they were at home. Nothing on your router is open to strangers, except the VPN itself if it needs a port.</p><p>When you make the QR code, pick or type the address the server has <em>on the VPN</em>.</p></section>
<section><h3>Open to the internet</h3><p>Point a domain name at your public address, and forward the ports below from your router to the server. Phones need no VPN and can use Quick Connect.</p><p>Use strong passwords, turn on 2FA and install updates quickly. Some internet providers share one address between customers (CGNAT). Port forwarding can't work there, so use a VPN or a cloud server.</p></section>
</div>
<h3 id="ports">Ports</h3>
<p>The usual set for a public server is 80, 443, 8089, 8443 and 8446. No domain name? Open 8080 as well, for the QR code. Add the video ports only if you use video. If a firewall is already running on the server, the installer opens the ports there. A router or a cloud firewall you open yourself.</p>
{PORTS_TABLE}"""


def s_faq(g):
    return '<h2 id="faq">Questions</h2><div class="qa">' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in g.faq) + "</div>"


def ubuntu_body(g):
    hero = f"""
<section class="gh-hero">
<p class="eyebrow"><a href="/">CROW</a> · Complete guide</p>
<h1>How to self-host a TAK server</h1>
<p class="lede">To self-host a TAK server, install Ubuntu Server on a spare PC or a virtual machine, update it, then run one command to install CROW, a free and open-source TAK server. You answer five questions, sign in from a browser, and connect ATAK, iTAK or WinTAK with a QR code or a connection package. This guide shows every screen, starting from an empty computer.</p>
{chooser(g)}
<div class="cta"><a class="btn primary" href="#where">Start from nothing</a><a class="btn" href="#install">I already have Ubuntu</a><a class="btn" href="#questions">Explain the questions</a></div>
{fig("crow-map", "A self-hosted TAK server running: the CROW web console map with two connected devices, ALPHA 1 and BRAVO 1", "Where you end up: your own TAK server with two devices on the map. Click any picture on this page to enlarge it.", eager=True)}
<ul class="facts">
<li><strong>Free</strong><span>No licence, no user limit</span></li>
<li><strong>1 command</strong><span>installs the whole server</span></li>
<li><strong>5 questions</strong><span>all explained below</span></li>
<li><strong>About 10 minutes</strong><span>for the CROW install in our test</span></li>
</ul>
</section>"""

    need = g.part("need", "What you need") + f"""
<div class="table-wrap"><table>
<tr><th scope="row">A computer to be the server</th><td>A 64-bit Intel or AMD PC, a mini PC, a Proxmox host or a cloud server. Two CPU cores or more.</td></tr>
<tr><th scope="row">Memory</th><td>4 GB for the TAK server.</td></tr>
<tr><th scope="row">Disk</th><td>40 GB is a good start. CROW needs at least 20 GB free, and uses about 5 GB itself.</td></tr>
<tr><th scope="row">Internet</th><td>Needed during the install. No internet? Use the <a href="/offline-tak-server.html">offline bundle</a>.</td></tr>
<tr><th scope="row">A second computer</th><td>Your normal Windows, Mac or Linux computer, to copy and paste commands and open the web console.</td></tr>
<tr><th scope="row">A domain name</th><td>Optional. You can add one later.</td></tr>
</table></div>
<p>New to TAK? Read <a href="/what-is-a-tak-server.html">what a TAK server does</a> first. It takes a few minutes.</p>"""

    where = g.part("where", "Choose where to run it") + f"""
<p>All three end at the same place: a fresh Ubuntu Server. Pick one and follow its card.</p>
<ul class="paths">
<li><a href="#proxmox"><span class="tag">Popular for home labs</span><strong>Proxmox virtual machine</strong><span>You already run Proxmox, or want several servers on one box. Snapshots make mistakes easy to undo.</span><em>Go to part {g.n("proxmox")}</em></a></li>
<li><a href="#pc"><span class="tag">Simplest hardware</span><strong>Spare PC or mini PC</strong><span>The whole computer becomes the TAK server. Everything already on its disk is erased.</span><em>Go to part {g.n("pc")}</em></a></li>
<li><a href="#cloud"><span class="tag">No hardware</span><strong>Cloud server</strong><span>Rent a small server with a public address. Good when your team is spread out.</span><em>Go to part {g.n("cloud")}</em></a></li>
</ul>"""

    ubuntu = g.part("ubuntu", "Install Ubuntu Server", "under 20 minutes") + f"""
<p>The installer has no mouse. Move with the <kbd>arrow</kbd> keys or <kbd>Tab</kbd>, tick a box with <kbd>Space</kbd>, and press <kbd>Enter</kbd> to choose. The highlighted button is the one Enter presses.</p>
<h3>Language, keyboard and type</h3>
""" + cards([
        ("ubuntu-language", "Ubuntu Server installer language screen with English selected", "Language.", "Choose English, or your own language, and press Enter. If it offers to update the installer, continue without updating."),
        ("ubuntu-keyboard", "Ubuntu Server installer keyboard screen", "Keyboard.", "Pick your layout. Get this right, or symbols in your password will be wrong later."),
        ("ubuntu-type", "Ubuntu Server installer type screen with Ubuntu Server selected", "Type of install.", "Keep <b>Ubuntu Server</b>, not the minimized one. Leave third-party drivers unticked unless your hardware needs them."),
        ("ubuntu-network", "Ubuntu Server installer network screen showing address 192.168.1.50 from DHCP", "Network.", "You should see an address, here <code>192.168.1.50</code>. If there is none, check the cable."),
    ]) + """
<h3 id="fixed-ip">Give the server a fixed address</h3>
<p>Phones save the server's address, so it must not change. The easy way is to reserve the address in your router's settings and leave this screen alone. Or set it here:</p>
""" + cards([
        ("ubuntu-network-edit", "Ubuntu installer network menu with Edit IPv4 highlighted", "Edit IPv4.", "Move up to the network card, press Enter, and choose <b>Edit IPv4</b>."),
        ("ubuntu-network-fixed-address", "Ubuntu installer manual IPv4 form: subnet 192.168.1.0/24, address 192.168.1.50, gateway 192.168.1.1", "Choose Manual and fill it in.", "Use <em>your</em> network's numbers. The gateway is your router's address. Pick an address your router won't hand to something else. For name servers, use your router's address or <code>1.1.1.1,8.8.8.8</code>. Leave search domains blank."),
        ("ubuntu-network-done", "Ubuntu installer network screen showing a static address", "It now says static.", "Choose <b>Done</b>."),
        ("ubuntu-proxy", "Ubuntu installer proxy screen, left blank", "Proxy.", "Leave it blank, unless your workplace gave you one."),
    ], 5) + """
<h3>Disk</h3>
""" + cards([
        ("ubuntu-mirror", "Ubuntu installer mirror screen: This mirror location passed tests", "Mirror.", "Wait for “passed tests”, then <b>Done</b>. This is where Ubuntu downloads from."),
        ("ubuntu-storage", "Ubuntu installer guided storage screen using the entire disk", "Storage.", "Keep <b>Use an entire disk</b>. If the PC has more than one disk, check which one is chosen."),
        ("ubuntu-storage-summary", "Ubuntu installer storage summary showing 19 GB used of 40 GB", "Summary.", "Ubuntu gives itself only part of the disk. That's fine: you'll <a href=\"#whole-disk\">fix it in part " + str(g.n("update-linux")) + "</a>."),
        ("ubuntu-confirm-erase", "Ubuntu installer warning Confirm destructive action with Continue selected", "Confirm.", "This is the point of no return: the disk is erased. Choose <b>Continue</b>."),
    ], 9) + """
<h3>Your account and remote access</h3>
""" + cards([
        ("ubuntu-profile", "Ubuntu installer profile screen: server name crow, username takadmin", "Your account.", "We used the server name <code>crow</code> and the username <code>takadmin</code>. Pick a strong password and write it down. You need it often."),
        ("ubuntu-pro", "Ubuntu Pro screen with Skip for now selected", "Ubuntu Pro.", "Choose <b>Skip for now</b>."),
        ("ubuntu-openssh", "Ubuntu installer SSH screen with Install OpenSSH server ticked", "Tick “Install OpenSSH server”.", "<b>Don't miss this one.</b> Press Space to tick it. It lets you control the server, and paste commands, from your own computer."),
        ("ubuntu-snaps", "Ubuntu installer featured server snaps screen with nothing ticked", "Featured snaps.", "Tick nothing. Go to <b>Done</b>."),
        ("ubuntu-installing", "Ubuntu Server installing the system", "Wait.", "Ubuntu copies itself to the disk and downloads security updates."),
        ("ubuntu-complete", "Ubuntu Installation complete screen with Reboot Now selected", "Installation complete.", "Choose <b>Reboot Now</b>."),
        ("ubuntu-remove-medium", "Ubuntu message: Please remove the installation medium, then press ENTER", "Remove the installer.", "Unplug the USB stick and press Enter. On Proxmox, do the next step."),
        ("proxmox-cd-do-not-use-any-media", "Proxmox CD/DVD drive window with Do not use any media selected", "On Proxmox only.", "Go to <b>Hardware</b>, double-click <b>CD/DVD Drive</b>, choose <b>Do not use any media</b>, then <b>OK</b>. Press Enter in the console."),
    ], 13)

    login = g.part("login", "Log in from your own computer") + """
<p>First, log in once at the server itself with your username and password. Nothing shows while you type the password. That's normal.</p>
""" + cards([
        ("ubuntu-login-messages", "Ubuntu login prompt with startup messages printed over it", "Messages over the login?", "The first start prints messages on top of the prompt. Press Enter and <code>crow login:</code> comes back."),
        ("ubuntu-ip-address", "The command hostname -I printing 192.168.1.50", "Find the address.", "Type the command below. Ours is <code>192.168.1.50</code>. Use yours wherever this guide says that."),
    ]) + cmd("hostname -I") + note("The welcome text can show the wrong address", "At the very first login, ours said <code>10.10.10.2</code>, left over from when Ubuntu was built. Trust <code>hostname -I</code>.", "warn") + """
<p>Now go to your normal computer. Open <b>PowerShell</b> or <b>Terminal</b> on Windows, or <b>Terminal</b> on a Mac or Linux, and connect:</p>
""" + cmd("ssh takadmin@192.168.1.50") + fig("ssh-fingerprint", "The ssh command asking Are you sure you want to continue connecting", "The first time, it asks whether you trust this server. Type <code>yes</code> and press Enter, then type your password.") + fig("ssh-signed-in", "Signed in to the Ubuntu server over SSH", "You're in. The green <code>takadmin@crow</code> means your typing now goes to the server. You can unplug its screen and keyboard.")

    update_linux = g.part("update-linux", "Update Ubuntu and use the whole disk", "a few minutes") + """
<p>Install the latest fixes first. <code>sudo</code> means “do this as the administrator”, and asks for your password.</p>
""" + cmd("sudo apt update && sudo apt upgrade -y") + fig("ubuntu-upgrade", "Ubuntu installing updates with a progress bar at 44 percent", "Let it reach 100%. If a purple or blue box asks about restarting services, press Enter to accept.") + """
<h3 id="whole-disk">Use the whole disk</h3>
<p>If you kept Ubuntu's default disk layout, it uses only part of the disk. Our 40 GB disk had 11 GB free, and CROW wants at least 20. One command gives Ubuntu the rest, without losing anything:</p>
""" + cmd("sudo lvextend -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv") + fig("ubuntu-use-whole-disk", "Disk space before and after lvextend: 11 GB free becomes 29 GB free", "Before: 19 GB in size, 11 GB free. After: 38 GB in size, 29 GB free. <code>df -h /</code> shows the space.") + """
<p>On most cloud servers this isn't needed. If the command says the volume was not found, skip it.</p>
<p>On Proxmox, also install the small helper that lets Proxmox see the VM's address and shut it down cleanly:</p>
""" + cmd("sudo apt install -y qemu-guest-agent") + """
<p>Then restart, wait a minute, and connect with <code>ssh</code> again:</p>
""" + cmd("sudo reboot")

    install = g.part("install", "Install the TAK server", "about 10 minutes") + f"""
<p>Copy this one command, paste it into the SSH window and press Enter. In PowerShell, paste with a right-click.</p>
{cmd(INSTALL_CMD)}
{fig("crow-install-command", "The one-line CROW TAK server install command in a terminal", "Run it as your normal user. Don't put <code>sudo</code> in front, and don't run it as root.")}
<p>It may ask for your password. Then it installs everything the TAK server needs: the database, the message system, the video server, the web server and CROW itself. Lots of text scrolls past. Some lines say “warning” and that's fine.</p>
{fig("crow-installing", "The CROW installer downloading and installing its parts", "The installer at work.")}
{note("Stay nearby: the questions come partway through", "The first four questions appear after the packages and the database are ready, a few minutes in. The fifth comes near the end. The installer waits for you, so nothing breaks if you were away.")}
{note("Why does it say “Raven”?", "CROW is the TAK server. C4 Raven is the company that makes it. Some file, service and command names still use <code>raven</code>. It's the same thing.")}
<p>If the connection drops or the install stops, run the same command again. It carries on from where it stopped and remembers your answers.</p>"""

    questions = g.part("questions", "Every question explained") + """
<p>Type <code>y</code> or <code>n</code> and press Enter. Setting this up at home? The short answers are <b>n, n, y, n</b>, then just <b>Enter</b>.</p>
<div class="table-wrap"><table class="qtable">
<tr><th scope="col">The installer asks about</th><th scope="col">What it means</th><th scope="col">Home or VPN</th><th scope="col">Public with a domain</th></tr>
<tr><th scope="row"><a href="#q-turnstile">Cloudflare Turnstile</a></th><td>An “are you human?” check on the login page</td><td><b class="n">n</b></td><td><b class="y">y</b> if you have keys</td></tr>
<tr><th scope="row"><a href="#q-domain">Public domain name</a></th><td>A name such as tak.example.com, with a trusted certificate</td><td><b class="n">n</b></td><td><b class="y">y</b></td></tr>
<tr><th scope="row"><a href="#q-map">Web map</a></th><td>A live map in the web console</td><td><b class="y">y</b></td><td><b class="y">y</b></td></tr>
<tr><th scope="row"><a href="#q-8088">Unencrypted port 8088</a></th><td>For radios that can't use certificates</td><td><b class="n">n</b></td><td><b class="n">n</b></td></tr>
<tr><th scope="row"><a href="#q-fedhub">Federation Hub file</a></th><td>Links your server to other TAK servers</td><td><kbd>Enter</kbd></td><td><kbd>Enter</kbd></td></tr>
</table></div>
""" + question(1, "q-turnstile", "Enable Cloudflare Turnstile on the login page?",
        "Turnstile is a free check from Cloudflare that stops robots guessing passwords on your login page. It needs a free Cloudflare account, and everyone who signs in must be able to reach Cloudflare.",
        "<b>n</b>. Strangers can't reach your login page anyway.", "<b>y</b> if you have the two keys ready, otherwise <b>n</b>.",
        "crow-question-turnstile", "CROW installer asking whether to enable Cloudflare Turnstile",
        '<details class="more"><summary>What if I answer yes?</summary><p>It asks for a <b>site key</b> and a <b>secret key</b>. Create both in the Cloudflare dashboard under Turnstile, then paste them in.</p>' + fig("crow-question-turnstile-yes", "CROW installer asking for the Turnstile site key and secret key", "The keys here are made-up examples.") + "</details>") \
    + question(2, "q-domain", "Do you want to configure a public domain name?",
        "A domain is a name such as <code>tak.example.com</code> that points to your server. With one, CROW gets a free trusted certificate from Let's Encrypt, the browser warning goes away, and ATAK can use Quick Connect.",
        "<b>n</b>. Phones connect by scanning a QR code instead.", "<b>y</b>, once the name already points at the server and ports 80 and 443 are open.",
        "crow-question-domain", "CROW installer asking whether to configure a public domain name",
        '<details class="more"><summary>What if I answer yes?</summary><p>Type the name only, without <code>https://</code>. Let\'s Encrypt checks that the name really leads to your server, so set the DNS record first. The installer accepts the Let\'s Encrypt terms for you.</p>' + fig("crow-question-domain-yes", "CROW installer asking for the domain, with tak.example.com typed in") + '</details><p>Want to add a domain later? Run the installer again with the name in front of <code>bash</code>:</p>' + cmd(INSTALL_CMD.replace("| bash", "| RAVEN_DOMAIN=tak.example.com bash"))) \
    + question(3, "q-map", "Enable the web map?",
        "This adds a Map page to the web console, showing your team live. The map pictures come from public map services (OpenStreetMap, Google, Esri and CARTO), so the browsers that open the page contact them. ATAK's own maps are not affected.",
        "<b>y</b>.", "<b>y</b>, or <b>n</b> if your users must never contact outside servers.",
        "crow-question-map", "CROW installer asking whether to enable the web map") \
    + question(4, "q-8088", "Turn on the unencrypted device port 8088?",
        "Phones connect on port 8089, which is encrypted and checks each device's certificate. Port 8088 has neither. Anything that can reach it can put markers on everyone's map. It exists only for some radios and gateways that can't use certificates.",
        "<b>n</b>, unless a radio's instructions say you need it.", "<b>n</b>. Never open it to the internet.",
        "crow-question-8088", "CROW installer asking whether to turn on the unencrypted device port 8088") \
    + question(5, "q-fedhub", "Path to the Federation Hub file?",
        "Federation Hub shares chosen information with other organisations' TAK servers. It is a separate download from TAK.gov and needs an account there. One server on its own doesn't need it.",
        "Press <b>Enter</b> to skip.", "Press <b>Enter</b> to skip. You can add it later.",
        "crow-question-federation-hub", "CROW installer asking for the path to the Federation Hub file, Enter to skip",
        '<p>When you want it: <a href="/tak-server-federation.html">TAK server federation</a>.</p>')

    finish = g.part("finish", "Check it worked") + f"""
<p>At the end the installer tests itself. Every line should say <b>PASS</b>, followed by <b>Setup complete</b>, your server's address and the first username and password.</p>
{fig("crow-setup-complete", "CROW installer finished: every check says PASS, Setup complete, web address https://192.168.1.50 and the first sign-in", "All checks passed. Your TAK server is running. The yellow line only says that you skipped Federation Hub.")}"""

    look = g.part("look-after", "Update, back up and secure it") + f"""
<h3 id="update-crow">Update CROW</h3>
<p>The installer put the updater in your home folder. Run this when a new version comes out:</p>
{cmd("cd ~/c4raven-updater && git pull --ff-only && ./update.sh")}
{fig("crow-update", "The CROW updater finished, showing where it saved the backup", "It makes a backup first, updates, and checks that the server is healthy. It may ask about Federation Hub: press Enter to skip.")}
<h3 id="backup">Back up</h3>
<p>Each update saves the database, your certificates and your settings in <code>~/backups</code> on the server. A backup on the same disk doesn't help if that disk dies, so copy it to your own computer. No backup yet? Run the update command once and it makes one. Then run this on <em>your</em> computer, not the server:</p>
{cmd("scp -r takadmin@192.168.1.50:backups .")}
<p>Keep the copy private: it holds the server's keys. On Proxmox, also take a <b>Snapshot</b> of the VM before big changes, and set up a schedule under <b>Datacenter</b>, <b>Backup</b>. If an update goes wrong, <a href="{GITHUB}/c4raven-updater/blob/master/docs/details.md#rolling-back">roll back</a> from the backup.</p>
<h3 id="secure">Keep it safe</h3>
<ul class="ticks">
<li>Change the first password straight away. CROW makes you.</li>
<li>Turn on 2FA for every administrator.</li>
<li>Give each person their own user, so you can remove one without touching the rest.</li>
<li>Lost phone? Open that user's <b>Certificates</b> and revoke it. The device is cut off straight away.</li>
<li>Run <code>sudo apt update &amp;&amp; sudo apt upgrade -y</code> about once a month.</li>
</ul>
<p>After a restart or a power cut, CROW starts by itself. In our test the web console was back 45 seconds after the reboot command.</p>"""

    trouble = g.part("trouble", "Fix common problems") + f"""
<div class="table-wrap"><table>
<tr><th scope="col">Problem</th><th scope="col">What to do</th></tr>
<tr><th scope="row">“Don't run this as root”</th><td>Sign in as your normal user and run the install command again. Only have root? <a href="#cloud">Make a user</a>.</td></tr>
<tr><th scope="row">The install stopped</th><td>Read the last red line, then run the install command again. It carries on from there. If it still stops, run <code>cd ~/c4raven-updater &amp;&amp; ./finish-install.sh</code>.</td></tr>
<tr><th scope="row"><code>ssh</code> says “connection refused”</th><td>OpenSSH wasn't ticked during the Ubuntu install. At the server itself, run <code>sudo apt install -y openssh-server</code>.</td></tr>
<tr><th scope="row"><code>ssh</code> says “timed out”</th><td>The address is wrong, or your computer is on a different network, such as guest Wi-Fi. Check it with <code>hostname -I</code> on the server.</td></tr>
<tr><th scope="row">The web page won't open</th><td>Type <code>https://</code> in front of the address, and go past the certificate warning.</td></tr>
<tr><th scope="row">You can't sign in</th><td>The username is <code>Admin</code>. If the password doesn't work, run <code>cd ~/c4raven-updater &amp;&amp; ./diagnose-login.sh</code>. It explains why and changes nothing.</td></tr>
<tr><th scope="row">ATAK won't connect</th><td>Is the phone on the same network or VPN? Did you pick the right server address for the QR code? From outside, port 8089 must be open.</td></tr>
<tr><th scope="row">Quick Connect fails</th><td>It only works with a domain name. With an IP address, use the QR code.</td></tr>
<tr><th scope="row">Two users can't see each other</th><td>They need a group in common. Check them on the Groups page.</td></tr>
</table></div>
<p>Still stuck? Ask on <a href="{DISCORD}">Discord</a> or email <a href="mailto:support@c4raven.net">support@c4raven.net</a>. If you'd rather not run a server at all, C4 Raven also <a href="https://www.c4raven.net">hosts TAK servers</a>.</p>"""

    end = f"""
<div class="callout tested"><p class="callout-title">How we tested this guide</p><p>On 24 December 2026 we installed Ubuntu Server 26.04.1 and CROW 2.5.29 from an empty disk, on a virtual machine with 2 cores and 3.5 GB of memory, and took the pictures as we went. We also ran the update and backup commands and restarted the server. The Proxmox pictures come from a real Proxmox VE 9.3 install, where we created the VM and started the Ubuntu installer in it.</p><p>Not part of that test: the USB stick, cloud server, VPN, router and domain name steps, and real phones. The two devices on the map are simulated ones that signed in with certificates from the server. The addresses, names and keys are examples.</p></div>
<h2 id="next">What next</h2>
<ul class="link-list">
<li><a href="/connect-atak-itak-wintak.html">Connect ATAK, iTAK and WinTAK</a> in more detail</li>
<li><a href="/guide/">The CROW user guide</a>: every page of the web console</li>
<li><a href="/install.html">Other ways to install</a>: Rocky Linux, .deb, containers, or over an existing TAK Server</li>
<li><a href="/free-tak-server.html">Free TAK servers compared</a></li>
<li><a href="{SETUP}">CROW on GitHub</a></li>
</ul>"""
    return hero + need + where + s_proxmox(g) + s_pc(g) + s_cloud(g) + ubuntu + login + update_linux + install + questions + finish + s_first(g) + s_users(g) + s_devices(g) + s_outside(g) + look + trouble + s_faq(g) + end


def sidebar(g):
    li = "".join(f'<li><a href="#{i}"><span>{n}</span>{t}</a></li>' for n, (i, t) in enumerate(g.parts, 1))
    return f"""<aside class="sidebar toc-side"><nav aria-label="On this page"><details open><summary class="sidebar-title">On this page</summary><ol>{li}<li><a href="#faq"><span>?</span>Questions</a></li></ol></details></nav></aside>"""


UBUNTU_STEPS = [
    ("Prepare a computer or virtual machine", "where", "Use a spare 64-bit PC, a Proxmox virtual machine or a cloud server with 2 CPU cores, 4 GB of memory and 40 GB of disk.", "proxmox-create-confirm"),
    ("Install Ubuntu Server", "ubuntu", "Start from the Ubuntu Server 26.04 installer, use the entire disk, create a user, and tick Install OpenSSH server.", "ubuntu-openssh"),
    ("Log in from your computer", "login", "Find the server's address with hostname -I, then connect with ssh from PowerShell or Terminal.", "ssh-signed-in"),
    ("Update Ubuntu and use the whole disk", "update-linux", "Run sudo apt update && sudo apt upgrade -y, then sudo lvextend -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv.", "ubuntu-use-whole-disk"),
    ("Install the TAK server", "install", f"As your normal user, run: {INSTALL_CMD}", "crow-install-command"),
    ("Answer the five questions", "questions", "For a home or VPN server answer n to Cloudflare Turnstile, n to a public domain name, y to the web map, n to the unencrypted port 8088, and press Enter to skip Federation Hub.", "crow-question-8088"),
    ("Sign in and change the password", "first-login", "Open https:// and the server's address in a browser, sign in as Admin with the password password, and set your own password.", "crow-login"),
    ("Add a group and users", "users", "Add a group with Auto-join new users switched on, then add a user for each person.", "crow-add-user"),
    ("Connect ATAK, iTAK or WinTAK", "devices", "Choose Enroll device from the user's menu. ATAK scans the QR code; iTAK and WinTAK import the connection package.", "crow-enroll-steps"),
]


def howto(g):
    supply, tools, steps = g.howto
    return {"@context": "https://schema.org", "@type": "HowTo", "name": g.h1,
            "description": g.description, "image": f"{BASE}/img/self-host/crow-map.webp",
            "supply": [{"@type": "HowToSupply", "name": supply}],
            "tool": [{"@type": "HowToTool", "name": t} for t in tools],
            "step": [{"@type": "HowToStep", "position": i, "name": n, "text": t, "url": f"{BASE}{g.path}#{a}", "image": f"{BASE}/img/self-host/{im}.webp"}
                     for i, (n, a, t, im) in enumerate(steps, 1)]}


UBUNTU = Guide(
    path=PATH, name="Ubuntu", tag="Recommended", blurb="The easiest start, and the system CROW is tested on most.",
    short="How to self-host a TAK server",
    title="How to self-host a TAK server: full step-by-step guide",
    description="Self-host a TAK server from scratch: create a Proxmox VM or USB stick, install Ubuntu, install free CROW, and connect ATAK. Every screen and question shown.",
    h1="How to self-host a TAK server",
    parts=UBUNTU_PARTS, faq=UBUNTU_FAQ, body=ubuntu_body,
    howto=("A 64-bit Intel or AMD computer, Proxmox virtual machine or cloud server with 4 GB of memory and 40 GB of disk",
           ["Ubuntu Server 26.04", "CROW TAK server"], UBUNTU_STEPS))

GUIDES = [UBUNTU]


def render(g, page, crumbs, faq_ld):
    return page(g.path, g.title, g.description, g.body(g), sidebar=sidebar(g), wide=True,
                jsonld=[howto(g), faq_ld(g.faq), crumbs([("/", "CROW"), (g.path, g.short)])],
                og=(g.og, f"{g.h1}, by C4 Raven"), extra='<script src="/guide.js" defer></script>')
