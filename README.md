# c4-raven.github.io

Source of https://c4-raven.github.io, the documentation site for
[Raven](https://github.com/C4-Raven/c4raven-server-setup), the free,
self-hosted TAK server by [C4 Raven](https://www.c4raven.net).

Rebuild after the user guide changes:

```
python3 tools/build_site.py path/to/C4-Raven-User-Guide.docx
```

The guide chapters come from the Word user guide; the home, install, compare
and FAQ pages are in `tools/build_site.py`, and the how-to pages (offline,
federation, connecting devices, Rocky, Docker, free TAK server options) are in
`tools/seo_pages.py`. Search engine verification tokens and the IndexNow key
are constants at the top of `build_site.py`. Needs Python 3 and Pillow.

## Adding or updating an ATAK plugin

The Plugins page (https://c4-raven.github.io/plugins.html) lists every APK in
the `downloads` folder. No rebuild is needed:

1. On github.com, open this repository's `downloads` folder.
2. **Add file > Upload files**, drag in the TAK.gov-signed APK, and **Commit changes**.
   Keep TAK.gov's file name, `ATAK-Plugin-<Name>-<version>-<rev>-<atak>-civ-release.apk`:
   the page reads the plugin, version and ATAK version from it.
3. The page shows it within a minute or two. The highest rev is the main download;
   older ones are listed under "Older versions". Delete a file to take it down.

Only upload TAK.gov-signed builds: local test builds do not load on the standard ATAK.

The description of each plugin is in `plugins.json`, keyed by the `<Name>` part
of the file name (for example `FPVStreamer`). A plugin with no entry still shows,
with a plain description. Edit `plugins.json` on github.com the same way (pencil icon).
