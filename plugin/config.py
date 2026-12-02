"""GUI config widget for kfxgen (Preferences -> Plugins -> Customize).

Imported only in the GUI (from `config_widget()`), so Qt is imported here rather
than in the conversion worker. The settings are the global font-embedding and
native-table defaults; the per-conversion CLI flags can still disable them.
"""

from qt.core import QCheckBox, QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from calibre_plugins.kfxgen.kfxgen.native_generator import VALID_CDE_CONTENT_TYPES
from calibre_plugins.kfxgen.prefs import prefs


class ConfigWidget(QWidget):
    def __init__(self):
        QWidget.__init__(self)
        layout = QVBoxLayout(self)

        self.disable_fonts = QCheckBox("Do not embed fonts", self)
        self.disable_fonts.setToolTip(
            "Embedding is on by default, so a book's own @font-face fonts render "
            "on-device. Check this to skip embedding and use the font "
            "installed/selected on the Kindle instead. The per-conversion "
            "--kfxgen-disable-font-embedding option can also disable it."
        )
        self.disable_fonts.setChecked(bool(prefs["disable_font_embedding"]))
        layout.addWidget(self.disable_fonts)

        self.disable_tables = QCheckBox("Write tables as one paragraph per row", self)
        self.disable_tables.setToolTip(
            "Use this if a book's tables display badly on your Kindle. By default "
            "kfxgen writes native Kindle tables. The per-conversion "
            "--kfxgen-disable-native-tables option can also disable them."
        )
        self.disable_tables.setChecked(bool(prefs["disable_native_tables"]))
        layout.addWidget(self.disable_tables)

        self.open_at_cover = QCheckBox("Open new books at the cover", self)
        self.open_at_cover.setToolTip(
            "By default a new book opens where it marks the start of its text, "
            "usually the first chapter, as store books do. Check this to open "
            "it at the cover instead. The per-conversion --kfxgen-open-at-cover "
            "option can also turn it on."
        )
        self.open_at_cover.setChecked(bool(prefs["open_at_cover"]))
        layout.addWidget(self.open_at_cover)

        self.disable_pages = QCheckBox("Don't add estimated page numbers", self)
        self.disable_pages.setToolTip(
            "A book without page numbers of its own gets estimated ones, about "
            "one per 1,850 characters, so the Kindle can show pages and Go To "
            "Page. Check this to leave them out; the book then shows locations "
            "only. The per-conversion --kfxgen-disable-approximate-pages option "
            "can also turn them off."
        )
        self.disable_pages.setChecked(bool(prefs["disable_approximate_pages"]))
        layout.addWidget(self.disable_pages)

        book_type_row = QHBoxLayout()
        book_type_label = QLabel("Default book type:", self)
        self.book_type = QComboBox(self)
        self.book_type.addItems(list(VALID_CDE_CONTENT_TYPES))
        book_type_tip = (
            "Kindle content type written to cde_content_type: PDOC (personal "
            "document, default) or EBOK (book, needed for X-Ray and Word "
            "Wise). A book marked EBOK with an ASIN Amazon's store does not "
            "know can show a grey cover on the Kindle, and the Kindle replaces "
            "a cover thumbnail written for it once it goes online. The "
            "per-conversion --kfxgen-book-type option or KFX Output panel can "
            "also select EBOK."
        )
        book_type_label.setToolTip(book_type_tip)
        self.book_type.setToolTip(book_type_tip)
        saved_type = prefs["book_type"]
        if saved_type in VALID_CDE_CONTENT_TYPES:
            self.book_type.setCurrentText(saved_type)
        book_type_row.addWidget(book_type_label)
        book_type_row.addWidget(self.book_type)
        book_type_row.addStretch(1)
        layout.addLayout(book_type_row)
        layout.addStretch(1)

    def save_settings(self):
        prefs["disable_font_embedding"] = self.disable_fonts.isChecked()
        prefs["disable_native_tables"] = self.disable_tables.isChecked()
        prefs["open_at_cover"] = self.open_at_cover.isChecked()
        prefs["disable_approximate_pages"] = self.disable_pages.isChecked()
        prefs["book_type"] = self.book_type.currentText()
