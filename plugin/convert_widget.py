"""GUI conversion-options panel for kfxgen (Convert books -> KFX Output).

Imported only in the Calibre GUI (from ``KFXGenOutputPlugin.gui_configuration_widget``),
so Qt is never imported in the conversion worker or CLI path.
"""

from qt.core import QComboBox, QFormLayout, QLineEdit

from calibre.gui2 import error_dialog
from calibre.gui2.convert import Widget
from calibre_plugins.kfxgen.kfxgen.native_generator import (
    VALID_CDE_CONTENT_TYPES,
    validate_asin,
)


class KFXOutputWidget(Widget):
    TITLE = "KFX Output"
    HELP = "Options specific to KFX output."
    COMMIT_NAME = "kfxgen"
    ICON = "forward.png"

    def __init__(self, parent, get_option, get_help, db=None, book_id=None):
        Widget.__init__(self, parent, ["kfxgen_book_type", "kfxgen_asin"])
        self.initialize_options(get_option, get_help, db, book_id)
        try:
            from calibre_plugins.kfxgen.prefs import prefs

            if (
                self.opt_kfxgen_book_type.currentText() == "PDOC"
                and prefs.get("book_type", "PDOC") == "EBOK"
            ):
                self.opt_kfxgen_book_type.setCurrentText("EBOK")
        except Exception:  # noqa: BLE001
            pass
        self.opt_kfxgen_book_type.currentTextChanged.connect(self._sync_asin_enabled)
        self._sync_asin_enabled()

    def setupUi(self, form):
        layout = QFormLayout(form)

        self.opt_kfxgen_book_type = QComboBox(form)
        self.opt_kfxgen_book_type.addItems(list(VALID_CDE_CONTENT_TYPES))
        layout.addRow("Book &type:", self.opt_kfxgen_book_type)

        self.opt_kfxgen_asin = QLineEdit(form)
        self.opt_kfxgen_asin.setPlaceholderText(
            "Optional: 10 characters A-Z, 0-9 (empty = default digest)"
        )
        layout.addRow("&ASIN:", self.opt_kfxgen_asin)

    def _sync_asin_enabled(self):
        self.opt_kfxgen_asin.setEnabled(
            self.opt_kfxgen_book_type.currentText() == "EBOK"
        )

    def pre_commit_check(self):
        if not self.opt_kfxgen_asin.isEnabled():
            return True
        try:
            validate_asin(self.opt_kfxgen_asin.text())
        except ValueError as e:
            error_dialog(self, "Invalid ASIN", str(e), show=True)
            return False
        return True
