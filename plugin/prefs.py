"""Persistent plugin settings for kfxgen (Preferences -> Plugins -> Customize).

Qt-free so it is safe to import from the conversion worker (which reads the
setting) as well as the GUI config widget (which edits it). Stored at
``plugins/kfxgen.json`` in the Calibre config directory.
"""

from calibre.utils.config import JSONConfig

prefs = JSONConfig("plugins/kfxgen")

# Global default for the "Do not embed fonts" toggle. False -> embed the book's
# @font-face fonts (the default). The per-conversion CLI option
# `--kfxgen-disable-font-embedding` can also disable embedding; the two are OR'd.
prefs.defaults["disable_font_embedding"] = False

# Global default for "Write tables as one paragraph per row". False -> native
# Kindle tables (the default). The per-conversion CLI option
# `--kfxgen-disable-native-tables` can also disable them; the two are OR'd.
prefs.defaults["disable_native_tables"] = False

# Global default for "Open new books at the cover". False -> a book opens where
# it marks its text's start, as store books do (#579). The per-conversion CLI
# option `--kfxgen-open-at-cover` can also turn it on; the two are OR'd.
prefs.defaults["open_at_cover"] = False

# Global default for "Don't add estimated page numbers". False -> a book with
# no page numbers of its own gets approximate ones, placed as kfxlib places
# them (#586). The per-conversion CLI option
# `--kfxgen-disable-approximate-pages` can also turn them off; the two are OR'd.
prefs.defaults["disable_approximate_pages"] = False

# Global default for "Book type" (`cde_content_type` in `kindle_title_metadata`,
# #800). "PDOC" -> personal document (the default, byte-identical to prior
# versions). "EBOK" -> book (needed for X-Ray and Word Wise). The per-conversion
# `--kfxgen-book-type` option or KFX Output panel can also select EBOK.
prefs.defaults["book_type"] = "PDOC"
