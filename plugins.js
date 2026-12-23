// /plugins.html: list every ATAK-Plugin-*.apk in /downloads/ straight from GitHub, so a plugin
// uploaded on github.com shows here without rebuilding the site. The page already holds the list
// as it was at the last build; it stays if GitHub can't be asked (offline, rate limit).
// Same rules as plugins_from_folder() in tools/build_site.py.
(function () {
  "use strict";
  var REPO = "C4-Raven/c4-raven.github.io";
  var APK = /^ATAK-Plugin-(.+?)-(\d[\w.]*)-(\w+)-(\d+\.\d+\.\d+)-([a-z]+)-release\.apk$/;
  // Counts the download, then sends the browser on to /downloads/<file>.
  var GET = "https://get.c4raven.net/";
  var list = document.getElementById("plugin-list");
  if (!list || !window.fetch) return;

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function size(n) {
    return n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.round(n / 1024) + " KB";
  }
  function nums(s) {
    return (s.match(/\d+/g) || []).map(Number);
  }
  function newer(a, b) {
    // newest first: the r-number tak.gov signs (r9 > r7), then the version
    var ra = /^r?(\d+)$/.test(a.rev) ? +a.rev.replace("r", "") : 0;
    var rb = /^r?(\d+)$/.test(b.rev) ? +b.rev.replace("r", "") : 0;
    if (ra !== rb) return rb - ra;
    var va = nums(a.version), vb = nums(b.version);
    for (var i = 0; i < Math.max(va.length, vb.length); i++) {
      if ((va[i] || 0) !== (vb[i] || 0)) return (vb[i] || 0) - (va[i] || 0);
    }
    return 0;
  }
  function card(key, t, builds) {
    var b = builds[0];
    var name = t.name || key.replace(/([a-z])([A-Z])/g, "$1 $2");
    var features = (t.features || []).map(function (f) { return "<li>" + esc(f) + "</li>"; }).join("");
    var older = builds.slice(1).map(function (o) {
      return '<li><a href="' + GET + esc(o.file) + '" download>' + esc(o.version) + " (" + esc(o.rev) +
        "), ATAK " + esc(o.atak) + "</a> · " + size(o.size) + "</li>";
    }).join("");
    return '<section class="plugin" id="' + esc(key.toLowerCase()) + '">' +
      "<h2>" + esc(name) + ' <span class="small">' + esc(b.version) + " (" + esc(b.rev) + ")</span></h2>" +
      "<p>" + esc(t.summary || "An ATAK plugin by C4 Raven.") + "</p>" +
      (features ? "<ul>" + features + "</ul>" : "") +
      '<div class="table-wrap"><table>' +
      "<tr><th>Needs</th><td>ATAK-CIV " + esc(b.atak) + " and newer</td></tr>" +
      (t.works_with ? "<tr><th>Works with</th><td>" + esc(t.works_with) + "</td></tr>" : "") +
      "<tr><th>Signed by</th><td>TAK.gov (TAK Product Center), so it loads on the standard ATAK-CIV app</td></tr>" +
      "</table></div>" +
      (t.note ? '<div class="callout"><p>' + esc(t.note) + "</p></div>" : "") +
      '<p class="cta"><a class="btn primary" href="' + GET + esc(b.file) + '" download>Download ' + esc(name) +
      " (" + size(b.size) + ")</a></p>" +
      (older ? "<details><summary>Older versions</summary><ul>" + older + "</ul></details>" : "") +
      "</section>";
  }

  Promise.all([
    fetch("https://api.github.com/repos/" + REPO + "/contents/downloads", { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw new Error("GitHub " + r.status);
      return r.json();
    }),
    fetch("/plugins.json", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }),
  ]).then(function (res) {
    var files = res[0], text = res[1], groups = {};
    files.forEach(function (f) {
      var m = f.type === "file" && APK.exec(f.name);
      if (!m) return;
      (groups[m[1]] = groups[m[1]] || []).push({ file: f.name, version: m[2], rev: m[3], atak: m[4], size: f.size });
    });
    var keys = Object.keys(groups);
    if (!keys.length) return; // keep what the page was built with
    keys.sort(function (a, b) {
      return ((text[a] || {}).name || a).toLowerCase() < ((text[b] || {}).name || b).toLowerCase() ? -1 : 1;
    });
    list.innerHTML = keys.map(function (k) {
      return card(k, text[k] || {}, groups[k].sort(newer));
    }).join("");
  }).catch(function () { /* the built list stays */ });
})();
