"""Visual constants for the control panel, translated from the "Industry" design
system's tokens (blueprint/wireframe cards, muted blue accent, Barlow fonts) into
Qt stylesheet values.

The base palette (bg/surface/text/accent) is user-configurable at runtime via
ThemeConfig — see settings_dialog.py's Appearance section. Everything else (shades,
QSS strings) is derived from those four colors by the Theme class and recomputed
whenever the config changes, so already-built widgets can be restyled live.

Until the user picks their own colors (no saved theme_config.json), the theme follows
the OS light/dark setting — 'Default' in light mode, 'Dark' in dark mode — and switches
live if the OS setting changes. The derived colors are also pushed into the app-wide
QPalette, so widgets without an explicit stylesheet (dialog backgrounds, tab labels,
plain QLabels, message boxes) match the theme instead of the OS's own dark/light
palette — otherwise a light theme on a dark-mode OS renders dark text on dark dialogs.
"""
import json
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPalette

from paths import app_data_dir

# When frozen by PyInstaller, bundled data files are unpacked to sys._MEIPASS at
# runtime; when running from source, they live next to this script (mirrors app.py).
APP_DIR = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))
_FONTS_DIR = APP_DIR / 'resources' / 'fonts'

CONFIG_PATH = app_data_dir() / 'bible-presenter' / 'theme_config.json'

FONT_HEADING = '"Barlow Condensed", "Segoe UI Semibold", "Segoe UI", sans-serif'
FONT_BODY = '"Barlow", "Segoe UI", sans-serif'

_FONT_FILES = [
    'Barlow-Regular.ttf',
    'Barlow-Medium.ttf',
    'Barlow-Bold.ttf',
    'BarlowCondensed-Regular.ttf',
    'BarlowCondensed-SemiBold.ttf',
]


def load_fonts():
    """Registers the bundled Barlow/Barlow Condensed TTFs with Qt's font database, so
    FONT_HEADING/FONT_BODY resolve to the real typefaces instead of silently falling
    back to Segoe UI. Must run after a QApplication exists; safe to call more than
    once (Qt just re-registers the same families)."""
    from PySide6.QtGui import QFontDatabase
    for filename in _FONT_FILES:
        path = _FONTS_DIR / filename
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))

SPACE_2 = 7
SPACE_3 = 10
SPACE_4 = 14
SPACE_6 = 20

_ICON_CACHE_DIR = app_data_dir() / 'bible-presenter' / 'icons'


def _chevron_file_url(color: str, direction: str = 'down') -> str:
    """Renders a small flat chevron to a cached PNG file and returns a plain path to it
    for use in QSS url(). Qt's QSS image loader silently fails (blank icon, no error) on
    both data: URIs and file:// URIs — it wants a plain filesystem path — so the icon is
    written to disk once and referenced by its raw path."""
    _ICON_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _ICON_CACHE_DIR / f'chevron-{direction}-{color.lstrip("#")}.png'
    if not path.exists():
        from PySide6.QtCore import QPointF, Qt as _Qt
        from PySide6.QtGui import QImage, QPainter, QPainterPath, QPen

        scale = 4  # supersample then let Qt scale down, for a crisp look at small sizes
        w, h = 10 * scale, 6 * scale
        image = QImage(w, h, QImage.Format.Format_ARGB32)
        image.fill(_Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(color))
        pen.setWidthF(1.6 * scale)
        pen.setCapStyle(_Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(_Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        arrow_path = QPainterPath()
        if direction == 'down':
            arrow_path.moveTo(QPointF(1 * scale, 1 * scale))
            arrow_path.lineTo(QPointF(5 * scale, 5 * scale))
            arrow_path.lineTo(QPointF(9 * scale, 1 * scale))
        else:
            arrow_path.moveTo(QPointF(1 * scale, 5 * scale))
            arrow_path.lineTo(QPointF(5 * scale, 1 * scale))
            arrow_path.lineTo(QPointF(9 * scale, 5 * scale))
        painter.drawPath(arrow_path)
        painter.end()
        image.save(str(path), 'PNG')
    return path.as_posix()


_LUCIDE_DIR = APP_DIR / 'resources' / 'icons' / 'lucide'


def _lucide_svg_file_url(name: str, color: str, size: int = 20) -> str:
    """Renders a vendored Lucide icon (resources/icons/lucide/<name>.svg — MIT
    licensed, see https://lucide.dev) to a cached PNG and returns a plain filesystem
    path — for use in QSS url(), which (like _chevron_file_url) silently fails on
    both data: and file:// URIs and wants a raw path instead."""
    _ICON_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = _ICON_CACHE_DIR / f'lucide-{name}-{size}-{color.lstrip("#")}.png'
    if not cache_path.exists():
        from PySide6.QtCore import QByteArray, QRectF, Qt as _Qt
        from PySide6.QtGui import QImage, QPainter
        from PySide6.QtSvg import QSvgRenderer

        svg_path = _LUCIDE_DIR / f'{name}.svg'
        svg_data = svg_path.read_text(encoding='utf-8').replace('currentColor', color)
        scale = 4
        pixels = size * scale
        renderer = QSvgRenderer(QByteArray(svg_data.encode('utf-8')))
        image = QImage(pixels, pixels, QImage.Format.Format_ARGB32)
        image.fill(_Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # QSvgRenderer.render() without a target rect paints the SVG at its own
        # viewBox size (24x24) positioned at the image's origin, leaving most of a
        # larger canvas transparent — an explicit full-image rect is required to
        # actually scale the icon up to fill `size`, not just place it in a corner.
        renderer.render(painter, QRectF(0, 0, pixels, pixels))
        painter.end()
        image.save(str(cache_path), 'PNG')
    return cache_path.as_posix()


def lucide_icon(name: str, color: str, size: int = 20):
    """Same vendored Lucide icon as _lucide_svg_file_url, wrapped as a QIcon for
    widgets (QPushButton.setIcon etc.) rather than QSS url() references."""
    from PySide6.QtGui import QIcon

    return QIcon(_lucide_svg_file_url(name, color, size))


@dataclass
class ThemeConfig:
    bg: str = '#f2f2f3'
    surface: str = '#e9e9ea'
    text: str = '#1d1f20'
    accent: str = '#5980a6'
    display_bg: str = '#000000'
    display_text: str = '#ffffff'

    @classmethod
    def load(cls) -> 'ThemeConfig':
        try:
            data = json.loads(CONFIG_PATH.read_text())
            return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        except (FileNotFoundError, json.JSONDecodeError, TypeError):
            return cls()

    def save(self):
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(asdict(self), indent=2))

    @staticmethod
    def is_saved() -> bool:
        """Whether the user has ever picked their own colors. When not, the theme
        follows the OS light/dark setting instead (see Theme.attach_to_app)."""
        return CONFIG_PATH.exists()

    @staticmethod
    def clear_saved():
        """Forget the user's saved colors, returning to following the OS light/dark setting."""
        try:
            CONFIG_PATH.unlink()
        except FileNotFoundError:
            pass


# Built-in color presets, offered in the Appearance tab alongside manual swatch picking.
# Each entry sets every ThemeConfig field, so applying one fully replaces the palette
# (control panel + display screen) in a single click.
THEME_PRESETS: dict[str, ThemeConfig] = {
    'Default': ThemeConfig(),
    'Dark': ThemeConfig(
        bg='#1e1f22', surface='#2a2b2f', text='#e8e9eb', accent='#5b9bd5',
        display_bg='#000000', display_text='#ffffff',
    ),
    'Slate': ThemeConfig(
        bg='#eceff3', surface='#dfe3e9', text='#22282f', accent='#46647a',
        display_bg='#0c1116', display_text='#ffffff',
    ),
    'Warm': ThemeConfig(
        bg='#f5efe6', surface='#eae1d2', text='#2e2822', accent='#b8763e',
        display_bg='#1a120a', display_text='#fbf3e6',
    ),
    'Forest': ThemeConfig(
        bg='#eef2ec', surface='#dfe7db', text='#1f2a20', accent='#4a7856',
        display_bg='#0c130d', display_text='#eef2ec',
    ),
}


def _mix(color: str, target: str, amount: float) -> str:
    """Blends `color` toward `target` by `amount` (0-1); used to derive tints/shades
    (e.g. lighter/darker accent variants) from a single user-picked base color."""
    a, b = QColor(color), QColor(target)
    r = round(a.red() + (b.red() - a.red()) * amount)
    g = round(a.green() + (b.green() - a.green()) * amount)
    bl = round(a.blue() + (b.blue() - a.blue()) * amount)
    return QColor(r, g, bl).name()


class Theme(QObject):
    """Holds the live, derived color palette and the QSS strings built from it.
    Widgets read colors/styles off this object (e.g. `theme.instance.card_style`);
    calling apply() with a new ThemeConfig recomputes everything and emits `changed`
    so already-built widgets can restyle themselves without recreating the window."""

    changed = Signal()

    def __init__(self, config: ThemeConfig):
        super().__init__()
        self.config = config
        # True while there are no user-saved colors: the palette then tracks the OS
        # light/dark setting. Cleared as soon as the user picks a preset or a color.
        self.follows_system = not ThemeConfig.is_saved()
        self._app = None
        self._recompute()

    def apply(self, config: ThemeConfig, follows_system: bool = False):
        self.config = config
        self.follows_system = follows_system
        self._recompute()
        self._apply_app_palette()
        self.changed.emit()

    def attach_to_app(self, app):
        """Hook the theme up to the running QApplication: pick Default/Dark from the OS
        setting when following it, keep tracking OS changes live, and push the theme's
        colors into the app-wide palette. Call once, right after creating the app and
        before building any windows."""
        self._app = app
        hints = app.styleHints()
        if hasattr(hints, 'colorSchemeChanged'):
            hints.colorSchemeChanged.connect(self._on_system_color_scheme_changed)
        if self.follows_system:
            self.config = self.system_config()
            self._recompute()
        self._apply_app_palette()

    def follow_system(self):
        """Forget saved colors and go back to matching the OS light/dark setting."""
        ThemeConfig.clear_saved()
        self.follows_system = True
        self._sync_color_scheme()  # un-pin first so the OS's real scheme can be read
        self.apply(self.system_config(), follows_system=True)

    @staticmethod
    def system_is_dark() -> bool:
        app = QGuiApplication.instance()
        if app is None or not hasattr(app.styleHints(), 'colorScheme'):
            return False
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark

    @classmethod
    def system_config(cls) -> ThemeConfig:
        return replace(THEME_PRESETS['Dark' if cls.system_is_dark() else 'Default'])

    def _on_system_color_scheme_changed(self, _scheme):
        # Only reported while the scheme isn't pinned, i.e. while following the OS.
        if self.follows_system:
            new_config = self.system_config()
            if new_config != self.config:
                self.apply(new_config, follows_system=True)

    def _sync_color_scheme(self):
        """While following the OS, leave Qt's color scheme alone so OS changes keep being
        reported. With user-picked colors, pin Qt's scheme to the theme's own lightness,
        so native-drawn parts (Windows title bars, the Windows 11 style) agree with it
        rather than with the OS."""
        hints = self._app.styleHints() if self._app else None
        if hints is None or not hasattr(hints, 'setColorScheme'):
            return
        if self.follows_system:
            hints.unsetColorScheme()
        else:
            hints.setColorScheme(Qt.ColorScheme.Dark if self.is_dark else Qt.ColorScheme.Light)

    @property
    def is_dark(self) -> bool:
        return QColor(self.bg).lightnessF() < 0.5

    def _apply_app_palette(self):
        app = self._app
        if app is None:
            return
        palette = QPalette()
        text = QColor(self.text)
        muted = QColor(self.text_muted)
        for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
            palette.setColor(group, QPalette.ColorRole.Window, QColor(self.bg))
            palette.setColor(group, QPalette.ColorRole.WindowText, text)
            palette.setColor(group, QPalette.ColorRole.Base, QColor(self.surface))
            palette.setColor(group, QPalette.ColorRole.AlternateBase, QColor(self.bg))
            palette.setColor(group, QPalette.ColorRole.Text, text)
            palette.setColor(group, QPalette.ColorRole.Button, QColor(self.surface))
            palette.setColor(group, QPalette.ColorRole.ButtonText, text)
            palette.setColor(group, QPalette.ColorRole.ToolTipBase, QColor(self.surface))
            palette.setColor(group, QPalette.ColorRole.ToolTipText, text)
            palette.setColor(group, QPalette.ColorRole.PlaceholderText, muted)
            palette.setColor(group, QPalette.ColorRole.Highlight, QColor(self.text_selection_bg))
            palette.setColor(group, QPalette.ColorRole.HighlightedText, QColor(self.text_selection_text))
            palette.setColor(group, QPalette.ColorRole.Link, QColor(self.accent))
            palette.setColor(group, QPalette.ColorRole.Light, QColor(_mix(self.surface, '#ffffff', 0.3)))
            palette.setColor(group, QPalette.ColorRole.Midlight, QColor(_mix(self.surface, self.text, 0.08)))
            palette.setColor(group, QPalette.ColorRole.Mid, QColor(self.divider))
            palette.setColor(group, QPalette.ColorRole.Dark, QColor(_mix(self.surface, '#000000', 0.3)))
            palette.setColor(group, QPalette.ColorRole.Shadow, QColor('#000000'))
        for role in (
            QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
            QPalette.ColorRole.ButtonText, QPalette.ColorRole.PlaceholderText,
        ):
            palette.setColor(QPalette.ColorGroup.Disabled, role, muted)
        for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Base, QPalette.ColorRole.Button):
            palette.setColor(QPalette.ColorGroup.Disabled, role, palette.color(QPalette.ColorGroup.Active, role))
        self._sync_color_scheme()
        app.setPalette(palette)

    def _recompute(self):
        c = self.config
        self.bg = c.bg
        self.surface = c.surface
        self.text = c.text
        self.accent = c.accent

        # Tints wash the accent toward the background and "strong" accent shades push it
        # away from it, so on a dark theme they flip direction: a pale-white tint behind
        # light text (or dark accent text on a dark background) would be unreadable.
        dark = QColor(c.bg).lightnessF() < 0.5
        tint_base = c.bg if dark else '#ffffff'
        strong_base = '#ffffff' if dark else '#000000'
        self.accent_100 = _mix(c.accent, tint_base, 0.88)
        self.accent_600 = _mix(c.accent, '#000000', 0.08)
        self.accent_700 = _mix(c.accent, strong_base, 0.25)
        self.accent_800 = _mix(c.accent, strong_base, 0.45)
        self.divider = _mix(c.bg, c.text, 0.16)
        self.text_muted = _mix(c.text, c.bg, 0.4)
        # Selection/hover background: a much stronger tint than accent_100 (which is
        # nearly white and read as barely-there for selected rows/text). Kept apart
        # from accent_100 itself since that token is still used elsewhere (e.g. the
        # kicker/tag accents) where the very pale tint is correct.
        self.selection_bg = _mix(c.accent, tint_base, 0.65 if not dark else 0.55)
        self.selection_text = self.accent_800
        # Mouse text-selection (search box, dictionary popup, drag-selecting a word
        # in a verse row): needs to read unambiguously as "this text is highlighted"
        # even against selection_bg's own row-highlight tint sitting right behind it,
        # so this is the solid accent color itself rather than another soft wash.
        self.text_selection_bg = self.accent
        self.text_selection_text = '#ffffff'

        self.display_bg = c.display_bg
        self.display_text = c.display_text
        # Reference line and the "maximize text" corner badge read as a muted version of
        # the verse text, same idea as text_muted above but against the display's own
        # bg/text pair instead of the control panel's.
        self.display_text_muted = _mix(c.display_text, c.display_bg, 0.35)
        # Supplied-words italic gray: blended between the display's text and background so
        # it stays legible (and still reads as "muted") against whatever combination the
        # user picks, instead of a fixed #888888 that could vanish on a light background.
        self.display_supplied_words = _mix(c.display_text, c.display_bg, 0.45)

        self._chevron_down = _chevron_file_url(self.text)
        self._chevron_up = _chevron_file_url(self.text, direction='up')

        self._build_styles()

    def _build_styles(self):
        self.card_style = f"""
            QFrame#card {{
                background: transparent;
                border: 1px solid {self.divider};
                border-top: 3px solid {self.accent};
            }}
        """

        self.kicker_style = f"""
            color: {self.accent_700};
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 1px;
            font-family: {FONT_BODY};
        """

        _hover_shade = _mix(self.divider, self.text, 0.12)
        self.button_style = f"""
            QPushButton {{
                background: {self.divider};
                color: {self.text};
                border: 1px solid {self.divider};
                border-radius: 4px;
                padding: 6px 12px;
                font-family: {FONT_BODY};
            }}
            QPushButton:hover {{ background: {_hover_shade}; border-color: {_hover_shade}; }}
            QPushButton:pressed {{ background: {self.accent}; color: white; border-color: {self.accent}; }}
            QPushButton:checkable:checked {{ background: {self.accent}; color: white; border-color: {self.accent}; }}
        """

        self.primary_button_style = f"""
            QPushButton {{
                background: {self.accent};
                color: white;
                border: 1px solid {self.accent_700};
                border-radius: 4px;
                padding: 7px 12px;
                font-family: {FONT_BODY};
                font-weight: 600;
            }}
            QPushButton:hover {{ background: {self.accent_600}; }}
            QPushButton:pressed {{ background: {self.accent_700}; }}
            QPushButton:disabled {{ background: {self.divider}; color: {self.text_muted}; border-color: {self.divider}; }}
        """

        self.ghost_button_style = f"""
            QPushButton {{
                background: transparent;
                color: {self.text};
                border: 1px solid {self.divider};
                border-radius: 4px;
                padding: 6px 10px;
                font-family: {FONT_BODY};
            }}
            QPushButton:hover {{ background: {self.divider}; }}
            QPushButton:pressed {{ background: {self.accent}; color: white; border-color: {self.accent}; }}
            QPushButton:disabled {{ color: {self.text_muted}; border-color: {self.divider}; }}
        """

        # Borderless, flat style for lightweight paired nav controls (Previous/Next),
        # as opposed to ghost_button_style's bordered pill — these read as a tight nav
        # cluster, not two separate full-weight buttons pinned to opposite edges.
        self.flat_nav_button_style = f"""
            QPushButton {{
                background: transparent;
                color: {self.text};
                border: none;
                padding: 4px 8px;
                font-family: {FONT_BODY};
            }}
            QPushButton:hover {{ color: {self.accent}; }}
            QPushButton:disabled {{ color: {self.text_muted}; }}
        """

        _danger = '#c0392b'
        _danger_wash = _mix(self.divider, _danger, 0.12)
        self.danger_button_style = f"""
            QPushButton {{
                background: transparent;
                color: {_danger};
                border: 1px solid {_mix(self.divider, _danger, 0.35)};
                border-radius: 4px;
                padding: 6px 12px;
                font-family: {FONT_BODY};
            }}
            QPushButton:hover {{ background: {_danger_wash}; border-color: {_danger}; }}
            QPushButton:pressed {{ background: {_danger}; color: white; border-color: {_danger}; }}
        """

        self.combo_style = f"""
            QComboBox {{
                background: {self.surface};
                color: {self.text};
                border: 1px solid {self.divider};
                border-radius: 4px;
                padding: 5px 8px;
                font-family: {FONT_BODY};
                font-size: 13px;
            }}
            QComboBox:hover {{ border-color: {self.accent}; }}
            QComboBox::drop-down {{
                border: none;
                width: 26px;
            }}
            QComboBox::down-arrow {{
                image: url({self._chevron_down});
                width: 10px;
                height: 6px;
            }}
            QComboBox QAbstractItemView {{
                background: {self.bg};
                color: {self.text};
                border: 1px solid {self.divider};
                selection-background-color: {self.selection_bg};
                selection-color: {self.selection_text};
                outline: none;
                font-family: {FONT_BODY};
                font-size: 13px;
            }}
            QComboBox QAbstractItemView::item {{
                padding: 4px 8px;
                border: none;
            }}
            QComboBox QAbstractItemView::item:hover {{
                background: {self.selection_bg};
                color: {self.selection_text};
            }}
            QComboBox QAbstractItemView::item:selected {{
                background: {self.selection_bg};
                color: {self.selection_text};
            }}
        """

        self.checkbox_style = f"""
            QCheckBox {{
                color: {self.text};
                font-family: {FONT_BODY};
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border: 1px solid {self.divider};
                border-radius: 3px;
                background: {self.surface};
            }}
            QCheckBox::indicator:hover {{
                border-color: {self.accent};
            }}
            QCheckBox::indicator:checked {{
                background: {self.accent};
                border-color: {self.accent};
                image: url({_lucide_svg_file_url('check', '#ffffff', size=12)});
            }}
        """

        self.spinbox_style = f"""
            QSpinBox {{
                background: {self.surface};
                color: {self.text};
                border: 1px solid {self.divider};
                border-radius: 4px;
                padding: 5px 8px;
                font-family: {FONT_BODY};
                font-size: 13px;
                selection-background-color: {self.text_selection_bg};
                selection-color: {self.text_selection_text};
            }}
            QSpinBox:hover {{ border-color: {self.accent}; }}
            QSpinBox::up-button, QSpinBox::down-button {{
                border: none;
                width: 18px;
                background: transparent;
            }}
            QSpinBox::up-button {{ subcontrol-position: top right; }}
            QSpinBox::down-button {{ subcontrol-position: bottom right; }}
            QSpinBox::up-arrow {{
                image: url({self._chevron_up});
                width: 8px;
                height: 5px;
            }}
            QSpinBox::down-arrow {{
                image: url({self._chevron_down});
                width: 8px;
                height: 5px;
            }}
        """

        self.slider_style = f"""
            QSlider::groove:horizontal {{
                height: 4px;
                background: {self.divider};
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background: {self.accent};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                width: 16px;
                height: 16px;
                margin: -6px 0;
                background: {self.accent};
                border: 2px solid {self.bg};
                border-radius: 8px;
            }}
            QSlider::handle:horizontal:hover {{
                background: {self.accent_600};
            }}
        """

        self.input_style = f"""
            background: {self.surface};
            color: {self.text};
            border: 1px solid {self.divider};
            border-radius: 4px;
            padding: 5px 8px;
            font-family: {FONT_BODY};
            font-size: 13px;
            selection-background-color: {self.text_selection_bg};
            selection-color: {self.text_selection_text};
        """

        self.scroll_area_style = f"""
            QScrollArea {{ background: transparent; border: none; }}
            QScrollBar:vertical {{
                background: transparent;
                width: 10px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background: {self.divider};
                border-radius: 4px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover {{ background: {self.accent}; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
                background: transparent;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
        """

        self.tag_outline_style = f"""
            color: {self.accent};
            border: 1px solid {self.accent};
            border-radius: 3px;
            padding: 2px 9px;
            font-size: 11px;
            font-family: {FONT_BODY};
        """

        self.results_list_style = f"""
            QListWidget {{
                background: transparent;
                border-top: 1px solid {self.divider};
                border-left: none;
                border-right: none;
                border-bottom: none;
                font-family: {FONT_BODY};
                outline: none;
            }}
            QListWidget::item {{ border-bottom: 1px solid {self.divider}; }}
            QListWidget::item:selected {{ background: transparent; border-bottom: 1px solid {self.divider}; }}
            QListWidget::item:focus {{ background: transparent; border-bottom: 1px solid {self.divider}; outline: none; }}
            QListWidget::item:hover {{ background: {self.divider}; border-bottom: 1px solid {self.divider}; }}
        """

        # Unlike results_list_style (each row is an opaque rich-text QLabel widget, so
        # QSS never needs to color the text itself), the service list uses plain
        # QListWidgetItem text — Qt's default selection palette is white-on-accent,
        # which without an explicit `color` here goes white-on-transparent (i.e.
        # invisible against a light background) once selected.
        self.service_list_style = f"""
            QListWidget {{
                background: transparent;
                border: none;
                border-top: 1px solid {self.divider};
                font-family: {FONT_BODY};
                font-size: 13px;
                outline: none;
                color: {self.text};
            }}
            QListWidget::item {{ border-bottom: 1px solid {self.divider}; }}
            QListWidget::item:selected {{ background: {self.accent_100}; color: {self.selection_text}; }}
            QListWidget::item:hover {{ background: {self.divider}; }}
        """


instance = Theme(ThemeConfig.load())
