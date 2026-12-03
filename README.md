# c4-raven.github.io

Source of https://c4-raven.github.io, the documentation site for
[Raven](https://github.com/C4-Raven/c4raven-server-setup), the free,
self-hosted TAK server by [C4 Raven](https://www.c4raven.net).

Rebuild after the user guide changes:

```
python3 tools/build_site.py path/to/C4-Raven-User-Guide.docx
```

The guide chapters come from the Word user guide; the home, install, compare
and FAQ pages are in `tools/build_site.py`. Needs Python 3 and Pillow.
