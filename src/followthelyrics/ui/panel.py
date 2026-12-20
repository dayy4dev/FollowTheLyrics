import logging
from types import SimpleNamespace

from PyQt6.QtCore import QEasingCurve
from PyQt6.QtCore import QEvent
from PyQt6.QtCore import QPoint
from PyQt6.QtCore import QPointF
from PyQt6.QtCore import QPropertyAnimation
from PyQt6.QtCore import QRectF
from PyQt6.QtCore import QSize
from PyQt6.QtCore import Qt
from PyQt6.QtCore import QTimer
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QBrush
from PyQt6.QtGui import QColor
from PyQt6.QtGui import QCursor
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtGui import QFont
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtGui import QFontMetricsF
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtGui import QPainter
from PyQt6.QtGui import QPen
from PyQt6.QtGui import QPixmap
from PyQt6.QtGui import QRadialGradient
from PyQt6.QtWidgets import QButtonGroup
from PyQt6.QtWidgets import QColorDialog
from PyQt6.QtWidgets import QComboBox
from PyQt6.QtWidgets import QFrame
from PyQt6.QtWidgets import QGraphicsDropShadowEffect
from PyQt6.QtWidgets import QGraphicsOpacityEffect
from PyQt6.QtWidgets import QGridLayout
from PyQt6.QtWidgets import QHBoxLayout
from PyQt6.QtWidgets import QLabel
from PyQt6.QtWidgets import QLineEdit
from PyQt6.QtWidgets import QListWidget
from PyQt6.QtWidgets import QListWidgetItem
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtWidgets import QScrollArea
from PyQt6.QtWidgets import QSizePolicy
from PyQt6.QtWidgets import QSlider
from PyQt6.QtWidgets import QStackedWidget
from PyQt6.QtWidgets import QVBoxLayout
from PyQt6.QtWidgets import QWidget

from followthelyrics import i18n
from followthelyrics import version
from followthelyrics.addons.manager import localized
from followthelyrics.addons.ui_slots import UISlotRegistry
from followthelyrics.config import settings
from followthelyrics.desktop import ports
from followthelyrics.overlay import screens
from followthelyrics.playback import sites
from followthelyrics.system import hotkeys
from followthelyrics.ui import addons_page
from followthelyrics.ui import cyber_page
from followthelyrics.ui import logos
from followthelyrics.ui import widgets

logger = logging.getLogger(__name__)

TITLE_BAR = ports.TitleBarColors(
    caption="#0a0a0c", border="#2a2a2e", text="#f6f6f4"
)

SITE_URL = "https://war3l.github.io/FollowTheLyrics/"
AUTHOR_URL = "https://github.com/War3l"

IDLE_AURA = ("#3c3c42", "#26262a", "#303036")

PAGES = [
    (
        "home",
        "Accueil",
        "home",
        "Accueil",
        "Ce qui joue, et l'essentiel à portée de main.",
    ),
    (
        "display",
        "Affichage",
        "screen",
        "Affichage",
        "Où et comment les paroles s'affichent.",
    ),
    (
        "style",
        "Style",
        "style",
        "Style",
        "Couleurs, animation et police.",
    ),
    (
        "music",
        "Musique",
        "music",
        "Musique",
        "Sources, traduction et calage.",
    ),
    (
        "games",
        "Jeux",
        "game",
        "Jeux",
        "Les zones que les paroles évitent.",
    ),
    (
        "keys",
        "Raccourcis",
        "keys",
        "Raccourcis",
        "Ils marchent même en pleine partie.",
    ),
    (
        "general",
        "Général",
        "sliders",
        "Général",
        "Démarrage, mises à jour, à propos.",
    ),
]
PAGES.insert(
    6,
    (
        "addons",
        "Add-ons",
        "addons",
        "Add-ons",
        "Ajoute des jeux et des fonctions à l'appli.",
    ),
)
CATALOGUE_PAGE = (
    "addons",
    "Catalogue",
    "addons",
    "Add-ons",
    "Ajoute des jeux et des fonctions à l'appli.",
)
CYBER_PAGE = (
    "cyber",
    "Cyber 2077",
    "cyber",
    settings.CYBER_NAME if settings.CYBER else "Cyber 2077",
    "Le mod Cyberpunk, réglé d'ici pendant que tu joues.",
)


def main_pages_with_addons(addon_tabs):
    return list(PAGES) + [
        (f"addon-{addon_id}", title, "music", title, hint)
        for addon_id, title, hint in addon_tabs
    ]


class FontPreview(QWidget):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self._light_bg = False
        self.setFixedHeight(176)
        self.theme_btn = QPushButton(i18n.tr("Fond clair"), self)
        self.theme_btn.setProperty("role", "ghost")
        self.theme_btn.setFixedHeight(28)
        self.theme_btn.clicked.connect(self._toggle_bg)
        self._apply_theme_btn_style()

    def _apply_theme_btn_style(self):
        role = "preview_light" if self._light_bg else "ghost"
        self.theme_btn.setProperty("role", role)
        st = self.theme_btn.style()
        if st is not None:
            st.unpolish(self.theme_btn)
            st.polish(self.theme_btn)
        hint = self.theme_btn.sizeHint()
        self.theme_btn.setFixedSize(max(92, hint.width()), 34)
        self.theme_btn.move(self.width() - self.theme_btn.width() - 16, 12)

    def _toggle_bg(self):
        self._light_bg = not self._light_bg
        self.theme_btn.setText(
            i18n.tr("Fond sombre") if self._light_bg else i18n.tr("Fond clair")
        )
        self._apply_theme_btn_style()
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        hint = self.theme_btn.sizeHint()
        self.theme_btn.setFixedSize(max(92, hint.width()), 34)
        self.theme_btn.move(self.width() - self.theme_btn.width() - 16, 12)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        bg = QColor("#f4f4f6") if self._light_bg else QColor(widgets.WELL)
        label_col = QColor("#44444a") if self._light_bg else QColor(widgets.DIM)
        p.setPen(QPen(QColor(widgets.CARD_BORDER), 1))
        p.setBrush(bg)
        p.drawRoundedRect(r, 26, 26)
        p.setPen(label_col)
        p.setFont(widgets.ui_font(12))
        p.drawText(
            r.adjusted(20, 14, 0, 0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
            i18n.tr("Aperçu"),
        )
        cfg = self.app.cfg
        o = self.app.overlay
        sample_jp = "素敵な人に出会って"
        sample_tr = "bertemu orang yang baik"
        use_jp = bool(cfg.get("romaji", False)) or bool(
            cfg.get("translation", False)
        )
        text = sample_jp if use_jp else i18n.tr("Les paroles prennent vie")
        f = QFont(cfg.get("font", "Segoe UI"))
        f.setPixelSize(34)
        f.setWeight(QFont.Weight.Black)
        fm = QFontMetricsF(f)
        tw = fm.horizontalAdvance(text)
        if tw > r.width() - 48:
            f.setPixelSize(max(18, int(34 * (r.width() - 48) / tw)))
            fm = QFontMetricsF(f)
            tw = fm.horizontalAdvance(text)
        spans = (
            [
                (0, 2, "suteki"),
                (2, 3, "na"),
                (3, 4, "hito"),
                (4, 5, "ni"),
                (5, 8, "deatte"),
            ]
            if cfg.get("romaji", False)
            else None
        )
        sample_line = SimpleNamespace(
            time=0.0,
            text=text,
            chars=None,
            romaji_spans=spans,
            translation=sample_tr if cfg.get("translation", False) else "",
        )
        ruby_h = o.romaji_height(sample_line)
        tr_gap = o.translation_gap() if cfg.get("translation", False) else 0.0
        tr_h = 0.0
        tf = afm = None
        if cfg.get("translation", False):
            tf = o.small_font(
                float(cfg.get("translation_scale", 0.5)),
                italic=bool(cfg.get("translation_italic", True)),
            )
            afm = QFontMetricsF(tf)
            tr_h = afm.height()
        total_h = (
            fm.height() + ruby_h + (max(0.0, tr_gap) + tr_h if tr_h else 0.0)
        )
        x = r.center().x() - tw / 2
        y = r.center().y() + 8 - total_h / 2 + fm.ascent()
        saved_accent = o.accent
        if all(c.hsvSaturationF() < 0.10 for c in saved_accent):
            o.accent = [
                QColor("#ff8060"),
                QColor("#ff40a0"),
                QColor("#40c0ff"),
            ]
        try:
            o.draw_text_fx(
                p, text, f, x, y, o.fill_brush(x, tw, False), o.base_glow()
            )
            if spans:
                row = [(text, 0.0, tw, 0)]
                o.draw_row_ruby(
                    p, row, x, f, y, sample_line, 10.0, "simple", False
                )
            if tf is not None and afm is not None:
                tr_w = afm.horizontalAdvance(sample_tr)
                tr_x = r.center().x() - tr_w / 2
                tr_y = y + fm.descent() + ruby_h + tr_gap + afm.ascent()
                tr_col = QColor(cfg.get("translation_color", "#FFFFFF"))
                tr_col.setAlpha(
                    round(255 * float(cfg.get("translation_opacity", 0.82)))
                )
                tr_shadow = 1.0 if cfg.get("translation_shadow", True) else 0.0
                o.draw_text_fx(
                    p,
                    sample_tr,
                    tf,
                    tr_x,
                    tr_y,
                    QBrush(tr_col),
                    glow=0,
                    shadow=tr_shadow,
                )
        finally:
            o.accent = saved_accent


class SettingRow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.title_label: QLabel | None = None
        self.hint_label: QLabel | None = None


class Card(QFrame):
    def __init__(self, title=None, hint=None):
        super().__init__()
        self.setProperty("role", "card")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(24, 22, 24, 22)
        self.lay.setSpacing(14)
        self.rows = 0
        if title:
            t = QLabel(title)
            t.setProperty("role", "cardtitle")
            self.lay.addWidget(t)
            self.title_label = t
        if hint:
            h = QLabel(hint)
            h.setProperty("role", "hint")
            h.setWordWrap(True)
            self.lay.addWidget(h)
            self.hint_label = h

    def add(self, widget):
        self.lay.addWidget(widget)
        return widget

    def add_row(self, label, widget, hint=None):
        if self.rows:
            sep = QFrame()
            sep.setFixedHeight(1)
            sep.setProperty("role", "sep")
            self.lay.addWidget(sep)
        self.rows += 1
        w = SettingRow()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        box = QVBoxLayout()
        box.setSpacing(2)
        l1 = QLabel(label)
        l1.setProperty("role", "rowtitle")
        box.addWidget(l1)
        if hint:
            l2 = QLabel(hint)
            l2.setProperty("role", "hint")
            l2.setWordWrap(True)
            box.addWidget(l2)
            w.hint_label = l2
        lay.addLayout(box, 1)
        lay.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
        w.title_label = l1
        self.lay.addWidget(w)
        return w


def button(text, role="ghost"):
    b = QPushButton(text)
    b.setProperty("role", role)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def logo_label(key, name):
    size = 22
    label = QLabel()
    label.setFixedSize(size, size)
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    logo = logos.pixmap(key)
    if logo is not None:
        p.drawPixmap(
            QRectF(0, 0, size * 2, size * 2), logo, QRectF(logo.rect())
        )
    else:
        p.setPen(QPen(QColor(255, 255, 255, 90), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(1, 1, size * 2 - 2, size * 2 - 2))
        p.setPen(QColor(widgets.TEXT))
        p.setFont(widgets.ui_font(22, QFont.Weight.Bold))
        p.drawText(
            QRectF(0, 0, size * 2, size * 2),
            Qt.AlignmentFlag.AlignCenter,
            name[:1].upper(),
        )
    p.end()
    pm.setDevicePixelRatio(2.0)
    label.setPixmap(pm)
    return label


def translated(options):
    return {key: i18n.tr(label) for key, label in options.items()}


def hbox(*widgets, spacing=10, stretch=True):
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(spacing)
    for x in widgets:
        lay.addWidget(x)
    if stretch:
        lay.addStretch(1)
    return w


FRAME_EDGE = 6


class Panel(QWidget):
    _inline_addon_rows: list[tuple[Card, list[QWidget]]]
    _inline_addon_widgets: list[widgets.ColorCard]
    ui_slots: UISlotRegistry[Card]
    inline_slot_row_counts: dict[str, int]
    native_color_row: QHBoxLayout
    native_colors_card: Card
    color_cards: dict[str, widgets.ColorCard]

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setObjectName("Panel")
        self.setWindowTitle(settings.SHOWN_NAME)
        self.setWindowIcon(widgets.make_icon())
        self.resize(1260, 780)
        self.setMinimumSize(1140, 660)
        self._accent_name = None
        self._cover_src = None
        self._windowing = app.desktop.windowing
        self._can_glass = self._windowing.supports_backdrop()
        self._own_frame = self._windowing.custom_frame()
        self._glass_ok = False
        if self._can_glass:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._aura = [QColor(c) for c in IDLE_AURA]
        self._aura_from = list(self._aura)
        self._aura_to = list(self._aura)
        self._aura_anim = widgets.make_anim(self, self._aura_step, 1100)
        self._building = True
        self._key_note = ""

        self.sub_list = [CATALOGUE_PAGE]
        if app.cyber is not None:
            self.sub_list.append(CYBER_PAGE)
        self.addon_tabs = app.addons.tabs(i18n.language())
        self.main_pages = list(PAGES)
        if widgets.modern_ui_enabled():
            self.main_pages = main_pages_with_addons(self.addon_tabs)
        else:
            for addon_id, title, hint in self.addon_tabs:
                self.sub_list.append(
                    (f"addon-{addon_id}", title, "sliders", title, hint)
                )
        self.page_list = self.main_pages + self.sub_list[1:]
        self.current = "home"
        self.last_sub = "addons"
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.theme_sidebar = self.build_theme_sidebar()
        outer.addWidget(self.theme_sidebar)
        self.main_content = QWidget(self)
        outer.addWidget(self.main_content, 1)
        main = QVBoxLayout(self.main_content)
        main.setContentsMargins(36, 20, 22, 0)
        main.setSpacing(18)
        main.addWidget(self.build_topbar())
        self.theme_header = QLabel("FollowTheLyrics")
        self.theme_header.setProperty("themeHeader", True)
        main.addWidget(self.theme_header)
        self.theme_header_rule = QFrame()
        self.theme_header_rule.setProperty("themeRule", True)
        self.theme_header_rule.setFixedHeight(1)
        main.addWidget(self.theme_header_rule)
        self.subnav = widgets.TopNav(
            [
                (k, i18n.tr(label), icon)
                for k, label, icon, _t, _h in self.sub_list
            ],
            compact=True,
            colors={"cyber": ("#f3e600", "#0b0b0d")},
        )
        self.subnav.changed.connect(self.go)
        self.sub_row = QWidget()
        sub_lay = QHBoxLayout(self.sub_row)
        sub_lay.setContentsMargins(0, 0, 14, 0)
        sub_lay.addStretch(1)
        sub_lay.addWidget(self.subnav)
        sub_lay.addStretch(1)
        self.sub_row.hide()
        main.addWidget(self.sub_row)
        main.addSpacing(6)
        self.page_title = QLabel()
        self.page_title.setProperty("role", "pagetitle")
        self._title_glow = QGraphicsDropShadowEffect(self.page_title)
        self._title_glow.setOffset(0, 0)
        self._title_glow.setBlurRadius(34)
        self.page_title.setGraphicsEffect(self._title_glow)
        self.page_hint = QLabel()
        self.page_hint.setProperty("role", "pagehint")
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 16, 0)
        head.setSpacing(18)
        head.addWidget(self.page_title)
        head.addWidget(self.page_hint, 1, Qt.AlignmentFlag.AlignBottom)
        main.addLayout(head)
        ub = QHBoxLayout()
        ub.setContentsMargins(0, 0, 14, 0)
        ub.addWidget(self.build_update_bar())
        main.addLayout(ub)
        rb = QHBoxLayout()
        rb.setContentsMargins(0, 0, 14, 0)
        rb.addWidget(self.build_restart_bar())
        main.addLayout(rb)
        self.stack = QStackedWidget()
        self.pages = {}
        self.cyber = None
        self.addons = addons_page.AddonsPage(app, Card, button, hbox)
        self.ui_slots: UISlotRegistry[Card] = UISlotRegistry()
        builders = [
            ("home", self.build_home),
            ("display", self.build_display),
            ("style", self.build_style),
            ("music", self.build_music),
            ("games", self.build_games),
            ("keys", self.build_keys),
            ("addons", self.addons.cards),
            ("general", self.build_general),
        ]
        if app.cyber is not None:
            self.cyber = cyber_page.CyberPage(app.cyber, Card, button, hbox)
            builders.insert(5, ("cyber", self.cyber.cards))
        for addon_id, _title, _hint in self.addon_tabs:
            builders.append(
                (f"addon-{addon_id}", self.addon_tab_builder(addon_id))
            )
        for key, builder in builders:
            self.pages[key] = self.make_page(builder())
            self.stack.addWidget(self.pages[key])
        main.addWidget(self.stack, 1)
        self.inline_slot_row_counts = {
            slot: card.rows for slot, card in self.ui_slots.entries()
        }
        self._addon_cards = []
        self.refresh_addon_settings()

        self._fade_fx = None
        self._fade_anim = widgets.make_anim(self, self._fade_step, 240)
        self._fade_anim.finished.connect(self._fade_done)
        self._building = False
        self.refresh_theme_layout()
        self.apply_style(widgets.DEFAULT_ACCENT)
        self.go("home", animate=False)
        self.sync_from_cfg()
        self.hotkeys_changed()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(200)
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.tick)
        self.anim_timer.start(33)
        self.refresh()

    def build_theme_sidebar(self):
        sidebar = QFrame(self)
        sidebar.setObjectName("ThemeSidebar")
        sidebar.setFixedWidth(230)
        lay = QVBoxLayout(sidebar)
        lay.setContentsMargins(14, 24, 14, 22)
        lay.setSpacing(7)
        brand = QLabel("FollowTheLyrics")
        self.theme_brand = brand
        brand.setProperty("themeBrand", True)
        lay.addWidget(brand)
        edition = QLabel("")
        self.theme_subtitle = edition
        edition.setProperty("themeEdition", True)
        lay.addWidget(edition)
        lay.addSpacing(25)
        self.theme_sidebar_buttons = {}
        for key, raw_label, icon_name, _title, _hint in self.main_pages:
            control = QPushButton(i18n.tr(raw_label))
            pic = QPixmap(24, 24)
            pic.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pic)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            widgets.draw_icon(
                painter, icon_name, QRectF(2, 2, 20, 20), "#cfcfd6"
            )
            painter.end()
            control.setIcon(QIcon(pic))
            control.setIconSize(QSize(20, 20))
            control.setProperty("themeNav", True)
            control.setProperty("active", False)
            control.setCursor(Qt.CursorShape.PointingHandCursor)
            control.clicked.connect(
                lambda _checked=False, target=key: self.nav.select(target)
            )
            lay.addWidget(control)
            self.theme_sidebar_buttons[key] = control
        lay.addStretch(1)
        footer = QLabel(f"FollowTheLyrics  •  v{version.current()}")
        self.theme_footer = footer
        footer.setProperty("themeFooter", True)
        lay.addWidget(footer)
        sidebar.hide()
        return sidebar

    def refresh_theme_layout(self):
        sidebar = self.app.addons.theme_layout() == "sidebar"
        self.theme_sidebar.setVisible(sidebar)
        ui = self.app.addons.theme_ui()
        self.theme_brand.setText(ui.get("brand", "FollowTheLyrics"))
        self.theme_subtitle.setText(ui.get("subtitle", ""))
        self.theme_subtitle.setVisible(sidebar and bool(ui.get("subtitle")))
        self.theme_header.setText(
            ui.get("header", ui.get("brand", "FollowTheLyrics"))
        )
        self.theme_footer.setText(
            ui.get("footer", f"FollowTheLyrics  •  v{version.current()}")
        )
        self.theme_song_label.setText(
            ui.get("now_playing_label", i18n.tr("En cours"))
        )
        self.theme_lyric_label.setText(
            ui.get("lyrics_label", i18n.tr("Paroles en direct"))
        )
        self.theme_sidebar_buttons["home"].setText(
            ui.get("home_label", i18n.tr("Accueil"))
        )
        self.theme_sidebar_buttons["general"].setText(
            ui.get("settings_label", i18n.tr("Général"))
        )
        self.theme_song_label.setVisible(
            self.app.addons.theme_feature("labels")
        )
        self.theme_lyric_label.setVisible(
            self.app.addons.theme_feature("labels")
        )
        track_margin = 18 if self.app.addons.theme_feature("track") else 0
        track_layout = self.theme_track_frame.layout()
        lyrics_layout = self.theme_lyrics_frame.layout()
        if track_layout is not None:
            track_layout.setContentsMargins(
                track_margin, track_margin, track_margin, track_margin
            )
        if lyrics_layout is not None:
            lyric_margin = 18 if self.app.addons.theme_feature("lyrics") else 0
            lyrics_layout.setContentsMargins(
                lyric_margin,
                12 if lyric_margin else 0,
                lyric_margin,
                12 if lyric_margin else 0,
            )
        if widgets.modern_ui_enabled():
            self.nav_surface.setVisible(not sidebar)
            self.update_nav_arrows()
        else:
            self.nav.setVisible(not sidebar)
        self.brand_logo.setVisible(not sidebar)
        self.theme_header.setVisible(self.app.addons.theme_feature("header"))
        self.theme_header_rule.setVisible(
            self.app.addons.theme_feature("header")
        )
        margins = (24, 18, 24, 8) if sidebar else (36, 20, 22, 0)
        content_layout = self.main_content.layout()
        if content_layout is not None:
            content_layout.setContentsMargins(*margins)
        self._refresh_sidebar_selection()

    def _refresh_sidebar_selection(self):
        for key, control in self.theme_sidebar_buttons.items():
            active = key == self.current
            if control.property("active") != active:
                control.setProperty("active", active)
                style = control.style()
                if style is not None:
                    style.unpolish(control)
                    style.polish(control)

    def refresh_brand_logo(self):
        if widgets.theme_icon_active():
            image = widgets.icon_pixmap(184)
            image.setDevicePixelRatio(4.0)
        else:
            image = QPixmap(92, 92)
            image.fill(Qt.GlobalColor.transparent)
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            widgets.draw_logo_glow(painter, QRectF(14, 14, 64, 64))
            painter.end()
            image.setDevicePixelRatio(2.0)
        self.brand_logo.setPixmap(image)

    def build_topbar(self):
        if widgets.modern_ui_enabled():
            return self.build_modern_topbar()
        return self.build_classic_topbar()

    def build_classic_topbar(self):
        bar = QWidget()
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(0, 0, 14, 0)
        lay.setSpacing(12)
        logo = QLabel()
        self.brand_logo = logo
        self.refresh_brand_logo()
        logo.setFixedSize(46, 46)
        logo.setToolTip(f"{settings.SHOWN_NAME} {version.current()}")
        lay.addWidget(logo)
        self.version = version.current()
        lay.addStretch(1)
        self.nav = widgets.TopNav(
            [(k, i18n.tr(label), icon) for k, label, icon, _t, _h in PAGES]
        )
        self.nav.changed.connect(self.go_main)
        lay.addWidget(self.nav)
        lay.addStretch(1)
        self.mini = widgets.MiniPlayer()
        self.mini.clicked.connect(lambda: self.nav.select("home"))
        lay.addWidget(self.mini)
        self.master_state = QLabel(bar)
        self.master_state.hide()
        self.master = widgets.Toggle()
        self.master.toggled.connect(self.on_master)
        lay.addWidget(self.master)
        self.topbar = bar
        self.window_buttons = {}
        if self._own_frame:
            lay.addSpacing(6)
            for kind, action in (
                ("min", self.showMinimized),
                ("max", self.toggle_maximized),
                ("close", self.close),
            ):
                b = widgets.WindowButton(kind)
                b.clicked.connect(action)
                lay.addSpacing(-6)
                lay.addWidget(b)
                self.window_buttons[kind] = b
        return bar

    def build_modern_topbar(self):
        bar = QWidget()
        grid = QGridLayout(bar)
        grid.setContentsMargins(0, 0, 14, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(0)

        left = QWidget(bar)
        left_lay = QHBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        logo = QLabel()
        self.brand_logo = logo
        self.refresh_brand_logo()
        logo.setFixedSize(46, 46)
        logo.setToolTip(f"{settings.SHOWN_NAME} {version.current()}")
        left_lay.addWidget(logo)
        left_lay.addStretch(1)
        self.version = version.current()

        center = widgets.NavSurface(bar)
        self.nav_surface = center
        center_lay = QHBoxLayout(center)
        center_lay.setContentsMargins(4, 1, 4, 1)
        center_lay.setSpacing(0)
        self.nav = widgets.TopNav(
            [
                (k, i18n.tr(label), icon)
                for k, label, icon, _t, _h in self.main_pages
            ],
            spacious=True,
        )
        self.nav.changed.connect(self.go_main)
        self.nav.scroll_requested.connect(self.wheel_main_nav)
        center.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.nav_scroll = QScrollArea()
        self.nav_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.nav_scroll.setWidgetResizable(False)
        self.nav_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.nav_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.nav_scroll.setFixedHeight(self.nav.H + 2)
        self.nav_scroll.setMinimumWidth(120)
        self.nav_scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.nav_scroll.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.nav_scroll.setWidget(self.nav)
        self.nav_surface.installEventFilter(self)
        self.nav_back = widgets.NavScrollButton(-1)
        self.nav_forward = widgets.NavScrollButton(1)
        self.nav_back.setToolTip(i18n.tr("Previous tabs"))
        self.nav_forward.setToolTip(i18n.tr("Next tabs"))
        self.nav_back.clicked.connect(lambda: self.scroll_main_nav(-1))
        self.nav_forward.clicked.connect(lambda: self.scroll_main_nav(1))
        center_lay.addWidget(self.nav_back)
        center_lay.addWidget(self.nav_scroll, 1)
        center_lay.addWidget(self.nav_forward)
        nav_bar = self.nav_scroll.horizontalScrollBar()
        self.nav_scroll_anim: QPropertyAnimation | None = None
        if nav_bar is not None:
            self.nav_scroll_anim = QPropertyAnimation(nav_bar, b"value", self)
            self.nav_scroll_anim.setDuration(240)
            self.nav_scroll_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            nav_bar.rangeChanged.connect(
                lambda _minimum, _maximum: self.update_nav_arrows()
            )
            nav_bar.valueChanged.connect(
                lambda _value: self.update_nav_arrows()
            )

        right = QWidget(bar)
        right_lay = QHBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(12)
        self.mini = widgets.MiniPlayer()
        self.mini.clicked.connect(lambda: self.nav.select("home"))
        right_lay.addWidget(self.mini)
        self.master_state = QLabel(bar)
        self.master_state.hide()
        self.master = widgets.Toggle()
        self.master.toggled.connect(self.on_master)
        right_lay.addWidget(self.master)

        self.window_buttons = {}
        if self._own_frame:
            right_lay.addSpacing(6)
            for kind, action in (
                ("min", self.showMinimized),
                ("max", self.toggle_maximized),
                ("close", self.close),
            ):
                control = widgets.WindowButton(kind)
                control.clicked.connect(action)
                right_lay.addSpacing(-6)
                right_lay.addWidget(control)
                self.window_buttons[kind] = control

        grid.setColumnStretch(1, 1)
        grid.addWidget(left, 0, 0, Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(center, 0, 1)
        grid.addWidget(right, 0, 2, Qt.AlignmentFlag.AlignRight)
        self.topbar = bar
        self.update_nav_arrows()
        return bar

    def toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.Type.WindowStateChange:
            b = (
                self.window_buttons.get("max")
                if hasattr(self, "window_buttons")
                else None
            )
            if b is not None:
                b.set_kind("restore" if self.isMaximized() else "max")

    def frame_hit(self):
        pos = self.mapFromGlobal(QCursor.pos())
        x, y, w = pos.x(), pos.y(), self.width()
        if not self.isMaximized():
            edge = FRAME_EDGE
            if y < edge:
                return "top" + (
                    "left" if x < edge else "right" if x >= w - edge else ""
                )
        bar = getattr(self, "topbar", None)
        if bar is None:
            return None
        bottom = bar.mapTo(self, QPoint(0, bar.height())).y() + 10
        if y >= bottom:
            return None
        child = self.childAt(pos)
        if child is None or child in (
            self,
            bar,
            self.main_content,
            self.brand_logo,
            self.theme_header,
        ):
            return "caption"
        return None

    def nativeEvent(self, kind, message):
        if self._own_frame:
            result = self._windowing.frame_message(
                kind, int(message), self.frame_hit
            )
            if result is not None:
                return True, result
        return False, 0

    def on_master(self, on):
        self.master_state.setText(
            i18n.tr("Affichées") if on else i18n.tr("Masquées")
        )
        self.master.setToolTip(
            i18n.tr("Paroles affichées") if on else i18n.tr("Paroles masquées")
        )
        if not self._building:
            self.app.set_visible(on)

    def make_page(self, widgets):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        content = QWidget()
        content.setObjectName("Content")
        lay = QVBoxLayout(content)
        lay.setContentsMargins(0, 0, 14, 24)
        lay.setSpacing(14)
        for w in widgets:
            lay.addWidget(w)
        lay.addStretch(1)
        scroll.setWidget(content)
        return scroll

    def refresh_addon_settings(self):
        if getattr(self, "screen_box", None) is not None:
            self.refresh_screens()
        for card in self._addon_cards:
            card.setParent(None)
            card.deleteLater()
        self._addon_cards.clear()
        for card, added in self._inline_addon_rows:
            for widget in added:
                card.lay.removeWidget(widget)
                widget.setParent(None)
                widget.deleteLater()
        self._inline_addon_rows.clear()
        for name, count in self.inline_slot_row_counts.items():
            card = self.ui_slots.get(name)
            if card is not None:
                card.rows = count
        for widget in self._inline_addon_widgets:
            self.native_color_row.removeWidget(widget)
            self.color_group.removeButton(widget)
            widget.setParent(None)
            widget.deleteLater()
        self._inline_addon_widgets.clear()
        self.color_cards = {
            key: card
            for key, card in self.color_cards.items()
            if key in ("album", "white")
        }
        for choice in self.app.addons.inline_color_choices():
            addon_id = choice["addon_id"]
            setting = choice["setting"]
            active_setting = choice["active_setting"]
            key = f"addon:{addon_id}:{setting}"
            title = localized(choice["label"], i18n.language()) or setting
            card = widgets.ColorCard(
                key,
                title,
                i18n.tr("Choose your own lyric colour."),
                lambda addon=addon_id, setting=setting: [
                    QColor(self.app.addons.get_settings(addon)[setting])
                ],
            )
            card.clicked.connect(
                lambda _=False, addon=addon_id, active=active_setting: (
                    self.select_inline_color(addon, active)
                )
            )
            self.color_group.addButton(card)
            self.native_color_row.addWidget(card)
            self.color_cards[key] = card
            self._inline_addon_widgets.append(card)
            edit_button = button(i18n.tr("Choose custom colour"))
            edit_button.clicked.connect(
                lambda _=False, control=card, addon=addon_id, color=setting: (
                    self.pick_addon_color(control, addon, color)
                )
            )
            self.native_colors_card.add(edit_button)
            self._inline_addon_rows.append(
                (self.native_colors_card, [edit_button])
            )
        for info in self.app.addons.list_addons():
            if info.kind != "ftl" or not info.enabled:
                continue
            definitions = self.app.addons.setting_definitions(info.id)
            values = self.app.addons.get_settings(info.id)
            pages = {}
            for item in definitions:
                if (
                    item.get("hidden")
                    or item.get("placement") == "style.colors"
                ):
                    continue
                placement = item.get("placement")
                page = item.get("page") or "general"
                if placement is not None:
                    slot_card = self.ui_slots.get(placement)
                    if slot_card is None:
                        continue
                    card = slot_card
                else:
                    if page not in self.pages:
                        continue
                    if page not in pages:
                        card = Card(info.name)
                        pages[page] = card
                        content = self.pages[page].widget()
                        if content is None:
                            continue
                        layout = content.layout()
                        if layout is None:
                            continue
                        layout.insertWidget(layout.count() - 1, card)
                        self._addon_cards.append(card)
                    card = pages[page]
                before = card.lay.count()
                key = item["key"]
                if item["type"] == "boolean":
                    toggle = widgets.Toggle()
                    toggle.setChecked(bool(values[key]))
                    toggle.toggled.connect(
                        lambda value, addon=info.id, setting=key: (
                            self.save_addon_setting(addon, setting, value)
                        )
                    )
                    card.add_row(
                        localized(item.get("label"), i18n.language()) or key,
                        toggle,
                    )
                elif item["type"] == "color":
                    picker = QPushButton(str(values[key]).upper())
                    picker.setCursor(Qt.CursorShape.PointingHandCursor)
                    picker.setStyleSheet("color: " + str(values[key]) + ";")
                    picker.clicked.connect(
                        lambda _=False, control=picker, addon=info.id, setting=key: (
                            self.pick_addon_color(control, addon, setting)
                        )
                    )
                    card.add_row(
                        localized(item.get("label"), i18n.language()) or key,
                        picker,
                    )
                else:
                    text_field = QLineEdit(str(values[key]))
                    text_field.setMaxLength(2048)
                    text_field.editingFinished.connect(
                        lambda field=text_field, addon=info.id, setting=key: (
                            self.save_addon_setting(
                                addon, setting, field.text()
                            )
                        )
                    )
                    card.add_row(
                        localized(item.get("label"), i18n.language()) or key,
                        text_field,
                    )
                if placement is not None:
                    added = []
                    for index in range(before, card.lay.count()):
                        layout_item = card.lay.itemAt(index)
                        if layout_item is None:
                            continue
                        layout_widget = layout_item.widget()
                        if layout_widget is not None:
                            added.append(layout_widget)
                    self._inline_addon_rows.append((card, added))
        if not getattr(self, "_building", True):
            self.sync_from_cfg()

    def select_native_color(self, key):
        for choice in self.app.addons.inline_color_choices():
            if choice["active"]:
                self.save_addon_setting(
                    choice["addon_id"], choice["active_setting"], False
                )
        self.set("color", key)
        self.sync_from_cfg()

    def select_inline_color(self, addon_id, active_setting):
        for choice in self.app.addons.inline_color_choices():
            wanted = choice["addon_id"] == addon_id
            if choice["active"] != wanted:
                self.save_addon_setting(
                    choice["addon_id"], choice["active_setting"], wanted
                )
        self.set("color", "white")
        self.sync_from_cfg()

    def pick_addon_color(self, control, addon_id, key):
        current = QColor(self.app.addons.get_settings(addon_id).get(key))
        selected = QColorDialog.getColor(current, self)
        if not selected.isValid():
            return
        value = selected.name()
        self.save_addon_setting(addon_id, key, value)
        if isinstance(control, widgets.ColorCard):
            for choice in self.app.addons.inline_color_choices():
                if choice["addon_id"] == addon_id and choice["setting"] == key:
                    self.select_inline_color(addon_id, choice["active_setting"])
                    break
            control.update()
        else:
            control.setText(value.upper())
            control.setStyleSheet("color: " + value + ";")

    def save_addon_setting(self, addon_id, key, value):
        try:
            self.app.addons.set_settings(addon_id, {key: value})
            definitions = self.app.addons.setting_definitions(addon_id)
            if any(
                item["key"] == key and item["type"] == "boolean"
                for item in definitions
            ):
                self.refresh_theme_layout()
                self.apply_style(QColor(self._accent_name))
                self.update()

        except Exception as exc:
            logger.exception("Could not save add-on setting")
            QMessageBox.warning(self, i18n.tr("Add-ons"), str(exc))

    def eventFilter(self, watched, event):
        if (
            widgets.modern_ui_enabled()
            and watched is getattr(self, "nav_surface", None)
            and event.type() == QEvent.Type.Resize
        ):
            QTimer.singleShot(0, self.update_nav_arrows)
        return super().eventFilter(watched, event)

    def animate_main_nav_to(self, target):
        scrollbar = self.nav_scroll.horizontalScrollBar()
        if scrollbar is None:
            return
        target = max(scrollbar.minimum(), min(scrollbar.maximum(), int(target)))
        animation = self.nav_scroll_anim
        if animation is None:
            scrollbar.setValue(target)
            return
        animation.stop()
        animation.setStartValue(scrollbar.value())
        animation.setEndValue(target)
        animation.start()

    def scroll_main_nav(self, direction):
        scrollbar = self.nav_scroll.horizontalScrollBar()
        viewport = self.nav_scroll.viewport()
        if scrollbar is not None and viewport is not None:
            step = max(180, int(viewport.width() * 0.65))
            self.animate_main_nav_to(scrollbar.value() + direction * step)

    def wheel_main_nav(self, delta):
        scrollbar = self.nav_scroll.horizontalScrollBar()
        if scrollbar is not None:
            self.animate_main_nav_to(scrollbar.value() + delta)

    def update_nav_arrows(self):
        scrollbar = self.nav_scroll.horizontalScrollBar()
        if scrollbar is None:
            self.nav_back.setEnabled(False)
            self.nav_forward.setEnabled(False)
            return
        available = self.nav_surface.contentsRect().width() - 8
        overflow = self.nav.width() > available
        self.nav_back.setVisible(overflow)
        self.nav_forward.setVisible(overflow)
        self.nav_back.setEnabled(scrollbar.value() > scrollbar.minimum())
        self.nav_forward.setEnabled(scrollbar.value() < scrollbar.maximum())

    def ensure_main_nav_visible(self, key):
        scrollbar = self.nav_scroll.horizontalScrollBar()
        viewport = self.nav_scroll.viewport()
        if scrollbar is None or viewport is None:
            return
        for index, (item_key, _title, _icon) in enumerate(self.nav.items):
            if item_key == key:
                rect = self.nav.seg_rect(index)
                left = scrollbar.value()
                width = viewport.width()
                if rect.left() < left:
                    self.animate_main_nav_to(int(rect.left()) - 14)
                elif rect.right() > left + width:
                    self.animate_main_nav_to(int(rect.right()) - width + 14)
                break

    def go_main(self, key):
        self.go(self.last_sub if key == "addons" else key)

    def go(self, key, animate=True):
        info = next(p for p in self.page_list if p[0] == key)
        if key == "addons":
            self.addons.shown()
        grouped = key in [p[0] for p in self.sub_list]
        self.current = key
        self._refresh_sidebar_selection()
        if grouped:
            self.last_sub = key
            self.subnav.select(key, emit=False)
        self.sub_row.setVisible(grouped and len(self.sub_list) > 1)
        self.nav.select("addons" if grouped else key, emit=False)
        if widgets.modern_ui_enabled():
            self.ensure_main_nav_visible("addons" if grouped else key)
        self.page_title.setText(i18n.tr(info[3]))
        self.page_hint.setText(i18n.tr(info[4]))
        page = self.pages[key]
        if self.stack.currentWidget() is page:
            return
        self._fade_done()
        self.stack.setCurrentWidget(page)
        page.verticalScrollBar().setValue(0)
        if animate and self.isVisible():
            self._fade_fx = QGraphicsOpacityEffect(page)
            self._fade_fx.setOpacity(0.0)
            page.setGraphicsEffect(self._fade_fx)
            widgets.run_anim(self._fade_anim, 0.0, 1.0)

    def _fade_step(self, v):
        page = self.stack.currentWidget()
        if self._fade_fx is not None and page is not None:
            self._fade_fx.setOpacity(v)
            page.move(0, round(16 * (1.0 - v)))

    def _fade_done(self):
        self._fade_anim.stop()
        page = self.stack.currentWidget()
        if self._fade_fx is not None and page is not None:
            page.setGraphicsEffect(None)
            page.move(0, 0)
        self._fade_fx = None

    def tick(self):
        if not self.isVisible():
            return
        page = self.nav.key()
        if page == "home" and self.eq.playing and self.eq.isVisible():
            self.eq.update()
        elif page == "display":
            for c in self.mode_cards.values():
                if c.alive():
                    c.update()

    def build_update_bar(self):
        bar = QFrame()
        bar.setProperty("role", "update")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(18, 12, 12, 12)
        lay.setSpacing(14)
        self.update_lbl = QLabel()
        self.update_lbl.setProperty("role", "rowtitle")
        self.update_lbl.setWordWrap(True)
        lay.addWidget(self.update_lbl, 1)
        self.update_btn = button(i18n.tr("Mettre à jour"), "main")
        self.update_btn.clicked.connect(self.on_update_click)
        lay.addWidget(self.update_btn)
        bar.hide()
        self.update_bar = bar
        return bar

    def build_restart_bar(self):
        bar = QFrame()
        bar.setProperty("role", "update")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(18, 12, 12, 12)
        lay.setSpacing(14)
        text = QLabel(
            i18n.tr(
                "Redémarre l'appli pour finir d'installer ou de retirer "
                "tes add-ons. Tu peux en ajouter d'autres avant."
            )
        )
        text.setProperty("role", "rowtitle")
        text.setWordWrap(True)
        lay.addWidget(text, 1)
        go = button(i18n.tr("Redémarrer l'appli"), "main")
        go.clicked.connect(self.app.restart)
        lay.addWidget(go)
        bar.hide()
        self.restart_bar = bar
        return bar

    def show_restart(self):
        self.restart_bar.show()

    def show_update(self, info):
        self.update_lbl.setText(
            i18n.tr(
                "La version {} est disponible. La mise à jour se fait "
                "toute seule, en gardant tes réglages."
            ).format(info["version"])
        )
        self.update_btn.setText(i18n.tr("Mettre à jour"))
        self.update_btn.setEnabled(True)
        self.update_bar.show()
        self.nav.set_badge("general", True)
        self.check_lbl.setText(
            i18n.tr("La version {} est disponible (bandeau en haut).").format(
                info["version"]
            )
        )
        self.check_btn.setEnabled(True)

    def on_update_click(self):
        self.update_btn.setEnabled(False)
        self.update_btn.setText(i18n.tr("Téléchargement…"))
        self.app.install_update()

    def update_progress(self, frac):
        self.update_btn.setText(
            i18n.tr("Téléchargement {} %").format(int(frac * 100))
        )
        if frac >= 1.0:
            self.update_lbl.setText(
                i18n.tr("Installation… l'appli va redémarrer toute seule.")
            )

    def update_failed(self, message):
        self.update_lbl.setText(message)
        self.update_btn.setText(i18n.tr("Réessayer"))
        self.update_btn.setEnabled(True)

    def on_check_click(self):
        self.check_btn.setEnabled(False)
        self.check_lbl.setText(i18n.tr("Recherche…"))
        self.app.check_update(manual=True)

    def update_none(self, error):
        self.check_btn.setEnabled(True)
        self.check_lbl.setText(
            i18n.tr("Impossible de joindre GitHub. Vérifie ta connexion.")
            if error
            else i18n.tr("Tu as déjà la dernière version.")
        )

    def addon_ui(self):
        return SimpleNamespace(
            Card=Card,
            button=button,
            hbox=hbox,
            widgets=widgets,
            tr=i18n.tr,
            lang=i18n.language(),
            player=self.app.player,
        )

    def addon_tab_builder(self, addon_id):
        def build():
            return self.app.addons.tab_widgets(addon_id, self.addon_ui())

        return build

    def refresh_addon_home(self):
        lay = self.addon_home_lay
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget() if item is not None else None
            if w is not None:
                w.hide()
                w.deleteLater()
        found = self.app.addons.home_widgets(self.addon_ui())
        for _addon_id, w in found:
            lay.addWidget(w)
        self.addon_home.setVisible(bool(found))

    def build_home(self):
        hero = Card()
        hero.setObjectName("ThemeNowPlaying")
        self.theme_song_label = QLabel(i18n.tr("En cours"))
        self.theme_song_label.setProperty("themeSongLabel", True)
        hero.add(self.theme_song_label)
        hero.lay.setSpacing(16)
        top = QHBoxLayout()
        top.setSpacing(22)
        self.cover = widgets.CoverView(148, 24)
        top.addWidget(self.cover, 0, Qt.AlignmentFlag.AlignTop)
        box = QVBoxLayout()
        box.setSpacing(4)
        state = QHBoxLayout()
        state.setSpacing(9)
        self.eq = widgets.Equalizer()
        state.addWidget(self.eq)
        self.state_lbl = QLabel(i18n.tr("En cours"))
        self.state_lbl.setProperty("role", "section")
        state.addWidget(self.state_lbl)
        state.addStretch(1)
        self.badge = QLabel()
        self.badge.setProperty("role", "badge")
        state.addWidget(self.badge)
        box.addLayout(state)
        box.addSpacing(6)
        self.np_title = QLabel()
        self.np_title.setProperty("role", "nptitle")
        self.np_title.setWordWrap(True)
        self.np_artist = QLabel()
        self.np_artist.setProperty("role", "npartist")
        self.np_artist.setWordWrap(True)
        box.addWidget(self.np_title)
        box.addWidget(self.np_artist)
        box.addStretch(1)
        self.progress = widgets.ProgressView()
        box.addWidget(self.progress)
        top.addLayout(box, 1)
        self.theme_track_frame = QFrame()
        self.theme_track_frame.setObjectName("ThemeTrackFrame")
        self.theme_track_frame.setLayout(top)
        hero.add(self.theme_track_frame)
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setProperty("role", "sep")
        hero.add(sep)
        self.theme_lyric_label = QLabel(i18n.tr("Paroles en direct"))
        self.theme_lyric_label.setProperty("themeSongLabel", True)
        hero.add(self.theme_lyric_label)
        self.lyric = QLabel()
        self.lyric.setProperty("role", "lyric")
        self.lyric.setWordWrap(True)
        self.lyric.setMinimumHeight(34)
        self.lyric_tr = QLabel()
        self.lyric_tr.setProperty("role", "hint")
        self.lyric_tr.setWordWrap(True)
        self.theme_lyrics_frame = QFrame()
        self.theme_lyrics_frame.setObjectName("ThemeLyricsFrame")
        lyrics_layout = QVBoxLayout(self.theme_lyrics_frame)
        lyrics_layout.setContentsMargins(0, 0, 0, 0)
        lyrics_layout.setSpacing(6)
        lyrics_layout.addWidget(self.lyric)
        lyrics_layout.addWidget(self.lyric_tr)
        hero.add(self.theme_lyrics_frame)

        self.fs_warn = QLabel()
        self.fs_warn.setProperty("role", "warn")
        self.fs_warn.setWordWrap(True)
        self.fs_warn.hide()

        self.tile_display = widgets.NavTile("screen", i18n.tr("Affichage"))
        self.tile_style = widgets.NavTile("style", i18n.tr("Style"))
        self.tile_game = widgets.NavTile("game", i18n.tr("Jeu détecté"))
        self.tile_display.clicked.connect(lambda: self.nav.select("display"))
        self.tile_style.clicked.connect(lambda: self.nav.select("style"))
        self.tile_game.clicked.connect(lambda: self.nav.select("games"))
        tiles = hbox(
            self.tile_display,
            self.tile_style,
            self.tile_game,
            spacing=14,
            stretch=False,
        )

        demo = Card()
        demo.setObjectName("ThemeQuickSettings")
        self.quick_mode = widgets.Segmented(
            {k: i18n.tr(title) for k, (title, _d) in settings.MODES.items()}
        )
        self.quick_mode.changed.connect(lambda k: self.set("mode", k))
        demo.add_row(i18n.tr("Mode d'affichage"), self.quick_mode)
        self.demo = widgets.Toggle()
        self.demo.toggled.connect(
            lambda v: None if self._building else self.app.set_demo(v)
        )
        demo.add_row(
            i18n.tr("Essayer sans musique"),
            self.demo,
            i18n.tr("Des paroles de démonstration, pour régler le style."),
        )
        self.addon_home = QWidget()
        self.addon_home_lay = QVBoxLayout(self.addon_home)
        self.addon_home_lay.setContentsMargins(0, 0, 0, 0)
        self.addon_home_lay.setSpacing(14)
        self.refresh_addon_home()
        return [hero, self.addon_home, self.fs_warn, tiles, demo]

    def build_display(self):
        modes = Card(
            i18n.tr("Mode"),
            i18n.tr(
                "Passe la souris sur une carte pour voir le mode en action."
            ),
        )
        cards = QHBoxLayout()
        cards.setSpacing(12)
        self.mode_group = QButtonGroup(self)
        self.mode_cards = {}
        for key, (raw_title, raw_desc) in settings.MODES.items():
            title, desc = i18n.tr(raw_title), i18n.tr(raw_desc)
            c = widgets.ModeCard(key, title, desc)
            self.mode_group.addButton(c)
            c.clicked.connect(lambda _=False, k=key: self.set("mode", k))
            cards.addWidget(c)
            self.mode_cards[key] = c
        modes.lay.addLayout(cards)

        place = Card(i18n.tr("Placement et taille"))
        self.position = widgets.Segmented(translated(settings.POSITIONS))
        self.position.changed.connect(lambda k: self.set("position", k))
        self.position_row = place.add_row(
            i18n.tr("Position"),
            self.position,
            i18n.tr("En haut de l'écran : à gauche, au centre ou à droite."),
        )
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(70, 160)
        self.size_slider.setSingleStep(5)
        self.size_slider.setFixedWidth(240)
        self.size_lbl = QLabel()
        self.size_lbl.setProperty("role", "value")
        self.size_lbl.setFixedWidth(52)
        self.size_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.size_slider.valueChanged.connect(self.on_size)
        self.size_slider.sliderReleased.connect(
            lambda: self.set("scale", self.size_slider.value() / 100)
        )
        place.add_row(
            i18n.tr("Taille du texte"),
            hbox(self.size_slider, self.size_lbl, stretch=False),
        )
        self.screen_box = QWidget()
        box = QHBoxLayout(self.screen_box)
        box.setContentsMargins(0, 0, 0, 0)
        self.screen_pick = None
        before = place.lay.count()
        self.screen_row = place.add_row(
            i18n.tr("Écran"),
            self.screen_box,
            i18n.tr("L'écran sur lequel les paroles s'affichent."),
        )
        item = place.lay.itemAt(before)
        self.screen_sep = item.widget() if item is not None else None
        self.refresh_screens()

        extra = Card(i18n.tr("Moments forts"))
        self.opt = {}
        self.title_drop = widgets.Segmented(translated(settings.TITLE_DROP))
        self.title_drop.changed.connect(lambda k: self.set("title_drop", k))
        extra.add_row(
            i18n.tr("Titre en géant"),
            self.title_drop,
            i18n.tr(
                "Quand le chanteur dit le titre du morceau, il s'affiche en très "
                "grand "
                "(en jeu : dans un espace libre, jamais sur l'action)."
            ),
        )
        self.opt["card"] = widgets.Toggle()
        extra.add_row(
            i18n.tr("Carte de la pochette"),
            self.opt["card"],
            i18n.tr(
                "Pochette, titre et artiste quelques secondes au début du morceau."
            ),
        )
        home = Card(
            i18n.tr("Now Playing appearance"),
            i18n.tr("Adjust the playback animation and progress on Home."),
        )
        self.home_visualizer_picker = widgets.Segmented(
            translated(settings.HOME_VISUALIZER_MODES)
        )
        self.home_visualizer_picker.changed.connect(
            lambda key: self.set("home_visualizer", key)
        )
        home.add_row(
            i18n.tr("Playback animation"),
            self.home_visualizer_picker,
            i18n.tr(
                "Animated activity indicator. It does not analyse live audio."
            ),
        )
        self.home_visualizer_speed = widgets.Segmented(
            translated(settings.HOME_VISUALIZER_SPEEDS)
        )
        self.home_visualizer_speed.changed.connect(
            lambda key: self.set("home_visualizer_speed", key)
        )
        self.home_speed_row = home.add_row(
            i18n.tr("Animation speed"),
            self.home_visualizer_speed,
        )
        self.home_progress_style = widgets.Segmented(
            translated(settings.HOME_PROGRESS_STYLES)
        )
        self.home_progress_style.changed.connect(
            lambda key: self.set("home_progress_style", key)
        )
        home.add_row(i18n.tr("Progress appearance"), self.home_progress_style)
        self.home_progress_time = widgets.Segmented(
            translated(settings.HOME_TIME_DISPLAYS)
        )
        self.home_progress_time.changed.connect(
            lambda key: self.set("home_progress_time", key)
        )
        home.add_row(i18n.tr("Progress time labels"), self.home_progress_time)
        self.ui_slots.register("display.placement", place)
        self.ui_slots.register("display.highlights", extra)
        self.ui_slots.register("display.now_playing", home)
        return [modes, place, extra, home]

    def build_style(self):
        self.preview = FontPreview(self.app)

        colors = Card(i18n.tr("Couleurs du texte"))
        row = QHBoxLayout()
        row.setSpacing(12)
        self.color_group = QButtonGroup(self)
        self.color_cards = {
            "album": widgets.ColorCard(
                "album",
                i18n.tr("Couleurs de l'album"),
                i18n.tr("Tirées de la pochette du morceau."),
                lambda: self.app.overlay.accent[:3],
            ),
            "white": widgets.ColorCard(
                "white",
                i18n.tr("Blanc lumineux"),
                i18n.tr("Blanc avec un léger halo."),
                lambda: [QColor("#ffffff")],
            ),
        }
        for key, c in self.color_cards.items():
            self.color_group.addButton(c)
            c.clicked.connect(
                lambda _=False, k=key: self.select_native_color(k)
            )
            row.addWidget(c)
        colors.lay.addLayout(row)
        self.native_color_row = row
        self.native_colors_card = colors
        self._inline_addon_widgets = []
        self._inline_addon_rows = []
        self._fx_sliders: dict[
            str, tuple[QSlider, QLabel, float, str, bool]
        ] = {}
        self._fx_colors: dict[str, QPushButton] = {}
        self._fx_rows: dict[str, QWidget] = {}

        fx = Card(i18n.tr("Effets du texte"))
        self.opt["shadow_enabled"] = widgets.Toggle()
        fx.add_row(
            i18n.tr("Ombre du texte"),
            self.opt["shadow_enabled"],
            i18n.tr("Ajoute une ombre portée derrière les lettres."),
        )
        self._add_slider_row(
            fx,
            "shadow_opacity",
            i18n.tr("Opacité de l'ombre"),
            0,
            100,
            100.0,
            "{:.0f} %",
        )
        self._add_slider_row(
            fx,
            "shadow_blur",
            i18n.tr("Flou de l'ombre"),
            0,
            200,
            100.0,
            "{:.0f} %",
            i18n.tr("0 % pour une ombre nette."),
        )
        self._add_slider_row(
            fx,
            "shadow_offset_x",
            i18n.tr("Décalage horizontal"),
            -16,
            16,
            1.0,
            "{:+.0f} px",
            is_int=True,
        )
        self._add_slider_row(
            fx,
            "shadow_offset_y",
            i18n.tr("Décalage vertical"),
            -16,
            16,
            1.0,
            "{:+.0f} px",
            is_int=True,
        )
        self._add_color_row(fx, "shadow_color", i18n.tr("Couleur de l'ombre"))
        self.opt["glow_enabled"] = widgets.Toggle()
        fx.add_row(
            i18n.tr("Halo lumineux"),
            self.opt["glow_enabled"],
            i18n.tr("Lueur colorée autour des paroles principales."),
        )
        self._add_slider_row(
            fx,
            "glow_intensity",
            i18n.tr("Intensité du halo"),
            0,
            200,
            100.0,
            "{:.0f} %",
        )
        self.opt["outline_enabled"] = widgets.Toggle()
        fx.add_row(
            i18n.tr("Contour du texte"),
            self.opt["outline_enabled"],
            i18n.tr("Bordure nette autour de chaque lettre."),
        )
        self._add_slider_row(
            fx,
            "outline_width",
            i18n.tr("Épaisseur du contour"),
            5,
            40,
            10.0,
            "{:.1f} px",
        )
        self._add_color_row(fx, "outline_color", i18n.tr("Couleur du contour"))
        reset_fx = button(i18n.tr("Réinitialiser l'apparence"), "ghost")
        reset_fx.clicked.connect(self._reset_appearance)
        fx.add_row(i18n.tr("Valeurs par défaut"), reset_fx)

        romaji_card = Card(i18n.tr("Romaji (japonais)"))
        self._add_slider_row(
            romaji_card,
            "romaji_scale",
            i18n.tr("Taille du romaji"),
            20,
            60,
            100.0,
            "{:.0f} %",
        )
        self._add_slider_row(
            romaji_card,
            "romaji_gap",
            i18n.tr("Écart vertical"),
            -6,
            16,
            1.0,
            "{:+.0f} px",
            is_int=True,
        )
        self._add_slider_row(
            romaji_card,
            "romaji_opacity",
            i18n.tr("Opacité du romaji"),
            20,
            100,
            100.0,
            "{:.0f} %",
        )
        self.opt["romaji_italic"] = widgets.Toggle()
        romaji_card.add_row(
            i18n.tr("Romaji en italique"), self.opt["romaji_italic"]
        )
        self.opt["romaji_shadow"] = widgets.Toggle()
        romaji_card.add_row(
            i18n.tr("Ombre du romaji"), self.opt["romaji_shadow"]
        )
        self._add_color_row(
            romaji_card, "romaji_color", i18n.tr("Couleur du romaji")
        )

        tr_card = Card(i18n.tr("Traduction"))
        self._add_slider_row(
            tr_card,
            "translation_scale",
            i18n.tr("Taille de la traduction"),
            30,
            80,
            100.0,
            "{:.0f} %",
        )
        self._add_slider_row(
            tr_card,
            "translation_gap",
            i18n.tr("Écart vertical"),
            -4,
            24,
            1.0,
            "{:+.0f} px",
            is_int=True,
        )
        self._add_slider_row(
            tr_card,
            "translation_opacity",
            i18n.tr("Opacité de la traduction"),
            20,
            100,
            100.0,
            "{:.0f} %",
        )
        self.opt["translation_italic"] = widgets.Toggle()
        tr_card.add_row(
            i18n.tr("Traduction en italique"), self.opt["translation_italic"]
        )
        self.opt["translation_shadow"] = widgets.Toggle()
        tr_card.add_row(
            i18n.tr("Ombre de la traduction"), self.opt["translation_shadow"]
        )
        self._add_color_row(
            tr_card, "translation_color", i18n.tr("Couleur de la traduction")
        )

        card_fx = Card(i18n.tr("Pochette (Notch)"))
        self.opt["card_blur"] = widgets.Toggle()
        card_fx.add_row(
            i18n.tr("Flou dépoli"),
            self.opt["card_blur"],
            i18n.tr(
                "Ajoute un effet verre dépoli à partir des couleurs de la pochette."
            ),
        )
        self._add_slider_row(
            card_fx,
            "card_blur_radius",
            i18n.tr("Intensité du flou"),
            0,
            32,
            1.0,
            "{:.0f} px",
            is_int=True,
        )
        self._add_slider_row(
            card_fx,
            "card_opacity",
            i18n.tr("Opacité de la pochette"),
            35,
            100,
            100.0,
            "{:.0f} %",
        )
        self._add_slider_row(
            card_fx,
            "card_frost",
            i18n.tr("Voile givré"),
            0,
            40,
            100.0,
            "{:.0f} %",
        )
        self.opt["card_always"] = widgets.Toggle()
        card_fx.add_row(
            i18n.tr("Toujours afficher"),
            self.opt["card_always"],
            i18n.tr("Garde le notch visible pendant toute la chanson."),
        )
        self._add_slider_row(
            card_fx,
            "card_duration",
            i18n.tr("Durée d'affichage"),
            20,
            150,
            10.0,
            "{:.1f} s",
        )
        preview_card_btn = button(i18n.tr("Aperçu du notch"), "ghost")
        preview_card_btn.clicked.connect(self.app.overlay.preview_card)
        card_fx.add_row(
            i18n.tr("Tester l'animation"),
            preview_card_btn,
            i18n.tr("Affiche le notch en haut de l'écran."),
        )

        motion = Card(i18n.tr("Animation"))
        self.style_picker = widgets.Segmented(translated(settings.STYLES))
        self.style_picker.changed.connect(lambda k: self.set("style", k))
        self.style_row = motion.add_row(
            i18n.tr("Arrivée des mots"),
            self.style_picker,
            i18n.tr("Pour les modes Classique et Edit."),
        )
        self.opt["beat"] = widgets.Toggle()
        motion.add_row(
            i18n.tr("Pulsation sur le beat"),
            self.opt["beat"],
            i18n.tr("Le texte grossit légèrement sur la grosse caisse."),
        )
        self.opt["particles"] = widgets.Toggle()
        motion.add_row(
            i18n.tr("Particules sur les mots tenus"),
            self.opt["particles"],
            i18n.tr("De petites étincelles quand le chanteur tient une note."),
        )
        self.opt["stack"] = widgets.Toggle()
        self.stack_row = motion.add_row(
            i18n.tr("Mots empilés"),
            self.opt["stack"],
            i18n.tr(
                "En mode Edit, des rangées de tailles différentes, la plus forte "
                "en couleur."
            ),
        )
        self.opt["tilt"] = widgets.Toggle()
        self.tilt_row = motion.add_row(
            i18n.tr("Effet 3D sur les côtés"),
            self.opt["tilt"],
            i18n.tr(
                "En mode Edit, les lignes à gauche et à droite partent en "
                "perspective."
            ),
        )

        fonts = Card(i18n.tr("Police"))
        self.font_search = QLineEdit()
        self.font_search.setPlaceholderText(i18n.tr("Rechercher une police…"))
        self.font_search.setClearButtonEnabled(True)
        self.font_search.textChanged.connect(self.filter_fonts)
        fonts.add(self.font_search)
        self.font_list = QListWidget()
        self.font_list.setFixedHeight(264)
        self.font_list.setVerticalScrollMode(
            QListWidget.ScrollMode.ScrollPerPixel
        )
        self.populate_fonts()
        self.font_list.currentItemChanged.connect(self.on_font)
        fonts.add(self.font_list)
        self.ui_slots.register("style.colors", colors)
        self.ui_slots.register("style.animation", motion)
        self.ui_slots.register("style.font", fonts)
        return [
            self.preview,
            colors,
            fx,
            romaji_card,
            tr_card,
            card_fx,
            motion,
            fonts,
        ]

    def build_music(self):
        src = Card(
            i18n.tr("Applis écoutées"),
            i18n.tr(
                "Décoche celles qui ne servent pas à la musique. Les médias de "
                "plus de 20 minutes sont "
                "toujours ignorés."
            ),
        )
        self.sources_box = QVBoxLayout()
        self.sources_box.setSpacing(12)
        src.lay.addLayout(self.sources_box)
        self._sources_shown = None

        web = Card(
            i18n.tr("Sites de musique dans le navigateur"),
            i18n.tr(
                "Quand le son vient de Chrome, Opera, Brave, Edge, Firefox… seuls "
                "ces sites affichent des "
                "paroles. Netflix, Twitch et les autres vidéos sont ignorés."
            ),
        )
        self.web_state = QLabel()
        self.web_state.setProperty("role", "hint")
        self.web_state.setWordWrap(True)
        self.web_state.hide()
        web.add(self.web_state)
        grid = QGridLayout()
        grid.setHorizontalSpacing(34)
        grid.setVerticalSpacing(12)
        off = set(self.app.cfg.get("sites_off", []))
        self.site_toggles = {}
        for i, (sid, label, _rx) in enumerate(sites.SITES):
            t = widgets.Toggle()
            t.setChecked(sid not in off)
            t.toggled.connect(
                lambda v, s=sid: self.app.set_site_enabled(s, bool(v))
            )
            self.site_toggles[sid] = t
            name = QLabel(label)
            name.setProperty("role", "rowtitle")
            cell = QHBoxLayout()
            cell.setContentsMargins(0, 0, 0, 0)
            cell.setSpacing(12)
            cell.addWidget(logo_label(sid, label))
            cell.addWidget(name, 1)
            cell.addWidget(t)
            grid.addLayout(cell, i // 2, i % 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        web.lay.addLayout(grid)
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setProperty("role", "sep")
        web.add(sep)
        other = widgets.Toggle()
        other.setChecked(bool(self.app.cfg.get("sites_other", False)))
        other.toggled.connect(
            lambda v: self.app.set_site_enabled(sites.OTHER, bool(v))
        )
        self.site_toggles[sites.OTHER] = other
        web.add_row(
            i18n.tr("Tous les autres sites"),
            other,
            i18n.tr(
                "À activer seulement si ta musique vient d'un site absent de la "
                "liste : les vidéos "
                "seront de nouveau suivies."
            ),
        )
        self._web_shown = None

        lyr = Card(i18n.tr("Paroles"))
        self.opt["translation"] = widgets.Toggle()
        lyr.add_row(
            i18n.tr("Traduction en français"),
            self.opt["translation"],
            i18n.tr(
                "Sous la ligne, pour les chansons qui ne sont pas en français."
            ),
        )
        self.translation_lang = QComboBox()
        self.translation_lang.setMinimumWidth(190)
        for code, label in settings.TRANSLATION_TARGETS.items():
            self.translation_lang.addItem(i18n.tr(label), code)
        self.translation_lang.currentIndexChanged.connect(
            self._on_translation_lang
        )
        self.translation_lang_row = lyr.add_row(
            i18n.tr("Langue de traduction"),
            self.translation_lang,
            i18n.tr(
                "Choisissez la langue cible pour la traduction des paroles."
            ),
        )
        self.opt["romaji"] = widgets.Toggle()
        lyr.add_row(
            i18n.tr("Romaji (japonais)"),
            self.opt["romaji"],
            i18n.tr("Sous la ligne, pour les chansons en japonais."),
        )
        self.opt["liriqo"] = widgets.Toggle()
        lyr.add_row(
            i18n.tr("Plus de mot à mot (LiriQo)"),
            self.opt["liriqo"],
            i18n.tr(
                "Quand un morceau n'a pas de mot à mot, demande à LiriQo, un "
                "service tiers qui regroupe d'autres sources. Le titre et "
                "l'artiste lui sont envoyés."
            ),
        )
        self.lyrics_source = widgets.Segmented(
            translated(settings.LYRIC_SOURCES)
        )
        self.lyrics_source.changed.connect(
            lambda k: self.set("lyrics_source", k)
        )
        lyr.add_row(
            i18n.tr("Source des paroles"),
            self.lyrics_source,
            i18n.tr(
                "Automatique essaie toutes les sources. Le choix compte pour "
                "les chansons pas encore trouvées."
            ),
        )
        later = button("−", "round")
        earlier = button("+", "round")
        reset = button(i18n.tr("Remettre à zéro"), "link")
        self.offset_lbl = QLabel()
        self.offset_lbl.setProperty("role", "bigvalue")
        self.offset_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.offset_lbl.setFixedWidth(78)
        later.clicked.connect(
            lambda: self.set("offset", round(self.app.cfg["offset"] - 0.1, 2))
        )
        earlier.clicked.connect(
            lambda: self.set("offset", round(self.app.cfg["offset"] + 0.1, 2))
        )
        reset.clicked.connect(lambda: self.set("offset", 0.0))
        self.offset_row = lyr.add_row(
            i18n.tr("Calage des paroles"),
            hbox(reset, later, self.offset_lbl, earlier, stretch=False),
            " ",
        )
        for key, t in self.opt.items():
            t.toggled.connect(lambda v, k=key: self.set(k, bool(v)))
        self.ui_slots.register("music.sources", src)
        self.ui_slots.register("music.web", web)
        self.ui_slots.register("music.lyrics", lyr)
        return [src, web, lyr]

    def refresh_web(self):
        seen = tuple(sorted(getattr(self.app, "browsers", {}).items()))
        if seen == self._web_shown:
            return
        self._web_shown = seen
        lines = []
        for app_id, (sid, ok) in seen:
            who = settings.app_label(app_id)
            if sid == sites.OTHER:
                lines.append(
                    i18n.tr("{} : site non reconnu, ").format(who)
                    + (i18n.tr("suivi quand même") if ok else i18n.tr("ignoré"))
                )
            else:
                lines.append(
                    f"{who} : {sites.SITE_NAMES.get(sid, sid)}"
                    + ("" if ok else i18n.tr(", ignoré"))
                )
        self.web_state.setText(i18n.tr("En ce moment — ") + " · ".join(lines))
        self.web_state.setVisible(bool(lines))

    def refresh_sources(self):
        blocked = list(self.app.cfg.get("sources_blocked", []))
        ids = list(
            dict.fromkeys(list(getattr(self.app, "sources", [])) + blocked)
        )
        state = (tuple(ids), tuple(blocked))
        if state == self._sources_shown:
            return
        self._sources_shown = state
        while self.sources_box.count():
            item = self.sources_box.takeAt(0)
            w = item.widget() if item else None
            if w:
                w.deleteLater()
        if not ids:
            lbl = QLabel(
                i18n.tr(
                    "Aucune appli détectée pour l'instant. Lance une musique."
                )
            )
            lbl.setProperty("role", "empty")
            self.sources_box.addWidget(lbl)
            return
        for app_id in ids:
            t = widgets.Toggle()
            t.setChecked(app_id not in blocked)
            t.toggled.connect(
                lambda v, a=app_id: self.app.set_source_enabled(a, v)
            )
            line = QWidget()
            lay = QHBoxLayout(line)
            lay.setContentsMargins(0, 0, 0, 0)
            name = QLabel(settings.app_label(app_id))
            name.setProperty("role", "rowtitle")
            lay.setSpacing(12)
            lay.addWidget(
                logo_label(logos.app_key(app_id), settings.app_label(app_id))
            )
            lay.addWidget(name, 1)
            lay.addWidget(t)
            self.sources_box.addWidget(line)

    def build_games(self):
        cur = Card()
        cap = QLabel(i18n.tr("Jeu détecté"))
        cap.setProperty("role", "section")
        cur.add(cap)
        self.profile_lbl = QLabel(i18n.tr("Bureau"))
        self.profile_lbl.setProperty("role", "nptitle")
        self.game_logo = QLabel()
        self.game_logo.setFixedSize(36, 36)
        self.game_logo.setScaledContents(True)
        self.game_logo.hide()
        cur.add(hbox(self.game_logo, self.profile_lbl, spacing=14))
        hint = QLabel(
            i18n.tr(
                "Les paroles contournent les zones importantes du jeu : vie, "
                "minimap, score, sorts…"
            )
        )
        hint.setProperty("role", "hint")
        hint.setWordWrap(True)
        cur.add(hint)
        draw = button(i18n.tr("Dessiner les zones…"), "main")
        show = button(i18n.tr("Voir les zones 5 secondes"))
        draw.clicked.connect(self.app.open_zone_editor)
        show.clicked.connect(self.app.show_zones)
        cur.add(hbox(draw, show))

        self.fs_warn2 = QLabel()
        self.fs_warn2.setProperty("role", "warn")
        self.fs_warn2.setWordWrap(True)
        self.fs_warn2.hide()

        how = Card(i18n.tr("Ajouter un jeu en 3 étapes"))
        self.step_labels = []
        for n in range(3):
            num = QLabel(str(n + 1))
            num.setProperty("role", "step")
            num.setFixedSize(30, 30)
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            txt = QLabel()
            txt.setProperty("role", "steptext")
            txt.setWordWrap(True)
            line = QWidget()
            lay = QHBoxLayout(line)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(14)
            lay.addWidget(num, 0, Qt.AlignmentFlag.AlignTop)
            lay.addWidget(txt, 1)
            how.add(line)
            self.step_labels.append(txt)
        self.step_labels[1].setText(
            i18n.tr(
                "Reviens ici : la capture s'ouvre toute seule. Dessine à la "
                "souris un rectangle "
                "sur chaque endroit à protéger."
            )
        )
        self.step_labels[2].setText(
            i18n.tr(
                "Clique sur « Enregistrer ». C'est appliqué tout de suite, sans "
                "relancer le jeu."
            )
        )

        tip = Card(i18n.tr("Le jeu cache les paroles ?"))
        t = QLabel(
            i18n.tr(
                "Mets tes jeux en « fenêtré sans bordure » dans leurs "
                "options vidéo. En plein écran exclusif, {} n'affiche "
                "aucune fenêtre par-dessus le jeu."
            ).format(self.app.desktop.name)
        )
        t.setProperty("role", "hint")
        t.setWordWrap(True)
        tip.add(t)
        self.ui_slots.register("games.current", cur)
        self.ui_slots.register("games.setup", how)
        self.ui_slots.register("games.tips", tip)
        return [cur, self.fs_warn2, how, tip]

    def build_keys(self):
        card = Card(
            i18n.tr("Tes raccourcis"),
            i18n.tr(
                "Clique sur un raccourci, puis appuie sur la nouvelle combinaison "
                "(avec Ctrl ou Alt, ou une touche F1 à F24). Échap annule, Suppr "
                "retire le raccourci."
            ),
        )
        self.key_buttons = {}
        for name, raw_label, _default in hotkeys.ACTIONS:
            label = i18n.tr(raw_label)
            b = widgets.HotkeyButton(self.app.hotkeys)
            b.started.connect(self.app.hotkeys.pause)
            b.ended.connect(self.app.hotkeys.resume)
            b.captured.connect(
                lambda combo, n=name: self.on_key_captured(n, combo)
            )
            card.add_row(label, b)
            self.key_buttons[name] = b
        self.key_msg = QLabel()
        self.key_msg.setProperty("role", "warn")
        self.key_msg.setWordWrap(True)
        self.key_msg.hide()
        reset = button(i18n.tr("Remettre les raccourcis d'origine"))
        reset.clicked.connect(self.on_keys_reset)
        if not self.app.hotkeys.available:
            unsupported = QLabel(
                i18n.tr(
                    "Les raccourcis clavier globaux ne sont pas encore "
                    "disponibles sur {}."
                ).format(self.app.desktop.name)
            )
            unsupported.setProperty("role", "hint")
            unsupported.setWordWrap(True)
            card.add(unsupported)
        return [card, self.key_msg, hbox(reset)]

    def on_key_captured(self, name, combo):
        stolen = self.app.set_hotkey(name, combo)
        self._key_note = (
            (
                i18n.tr(
                    "« {} » utilisait déjà {} : ce raccourci lui a été retiré."
                ).format(
                    i18n.tr(hotkeys.LABELS[stolen]),
                    self.app.hotkeys.pretty(combo),
                )
            )
            if stolen
            else ""
        )
        self.hotkeys_changed()

    def on_keys_reset(self):
        self._key_note = ""
        self.app.reset_hotkeys()
        self.hotkeys_changed()

    def hotkeys_changed(self):
        keys = self.app.cfg["hotkeys"]
        failed = [
            n for n in getattr(self.app, "hotkeys_failed", []) if keys.get(n)
        ]
        for name, b in self.key_buttons.items():
            b.set_combo(keys.get(name, ""), name in failed)
        notes = [self._key_note] if self._key_note else []
        if failed:
            notes.append(
                i18n.tr("{} refuse ").format(self.app.desktop.name)
                + ", ".join(self.app.hotkeys.pretty(keys[n]) for n in failed)
                + i18n.tr(
                    " : cette combinaison est déjà prise par une autre appli. "
                    "Choisis-en une autre."
                )
            )
        self.key_msg.setText("\n".join(notes))
        self.key_msg.setVisible(bool(notes))
        pretty = self.app.hotkeys.pretty
        capture = keys.get("capture", "")
        self.step_labels[0].setText(
            i18n.tr(
                "Dans le jeu, appuie sur {} : une capture est prise, sans "
                "les paroles."
            ).format(pretty(capture))
            if capture
            else i18n.tr(
                "Donne d'abord un raccourci à « Capturer le jeu » dans la "
                "page Raccourcis."
            )
        )
        up, down = keys.get("earlier", ""), keys.get("later", "")
        tip = i18n.tr(
            "Paroles en retard : appuie sur +. En avance : appuie sur −."
        )
        if up and down:
            tip += i18n.tr("\nEn jeu : {} et {}.").format(
                pretty(up), pretty(down)
            )
        self.offset_row.hint_label.setText(tip)

    def build_general(self):
        cards = []
        self.autostart = widgets.Toggle()
        self.autostart.setChecked(self.app.startup.enabled())
        self.autostart.toggled.connect(
            lambda v: None if self._building else self.app.startup.set(bool(v))
        )
        if self.app.startup.supports_autostart:
            start = Card(i18n.tr("Démarrage"))
            start.add_row(
                i18n.tr("Lancer avec {}").format(self.app.desktop.name),
                self.autostart,
                i18n.tr(
                    "Démarre tout seul à l'allumage du PC, discrètement près de "
                    "l'heure."
                ),
            )
            cards.append(start)
            self.ui_slots.register("general.startup", start)
        lang = Card(i18n.tr("Langue"))
        self.language = widgets.Segmented(dict(i18n.LANGUAGES), flags=True)
        self.language.set_value(i18n.language())
        self.language.changed.connect(self.app.set_language)
        lang.add_row(i18n.tr("Langue de l'appli"), self.language)
        cards.append(lang)
        self.ui_slots.register("general.language", lang)
        appearance = Card(i18n.tr("Apparence de l'application"))
        self.modern_ui = widgets.Toggle()
        self.modern_ui.setChecked(bool(self.app.cfg.get("modern_ui", False)))
        self.modern_ui.toggled.connect(lambda v: self.set("modern_ui", bool(v)))
        appearance.add_row(
            i18n.tr("Interface modernisée"),
            self.modern_ui,
            i18n.tr(
                "Navigation modernisée et texte plus net. Redémarrage requis."
            ),
        )
        cards.append(appearance)
        installation = self.app.installation
        if settings.FROZEN and installation is not None:
            setup = Card(i18n.tr("Installation"))
            if installation.running_installed():
                b = button(i18n.tr("Désinstaller"))
                b.clicked.connect(self.app.uninstall)
                setup.add_row(
                    i18n.tr("Installée sur ce PC"),
                    b,
                    i18n.tr(
                        "L'appli est dans le menu Démarrer et dans les "
                        "applications installées de {}."
                    ).format(self.app.desktop.name),
                )
            else:
                b = button(i18n.tr("Installer"))
                b.clicked.connect(self.app.install_here)
                setup.add_row(
                    i18n.tr("Installer sur ce PC"),
                    b,
                    i18n.tr(
                        "Range l'appli à sa place avec une icône dans le menu "
                        "Démarrer. Tu pourras ensuite jeter le fichier téléchargé."
                    ),
                )
            cards.append(setup)
            self.ui_slots.register("general.installation", setup)

        upd = Card(i18n.tr("Mises à jour"))
        self.check_btn = button(i18n.tr("Rechercher une mise à jour"))
        self.check_btn.clicked.connect(self.on_check_click)
        row = upd.add_row(
            i18n.tr("Version {}").format(self.version),
            self.check_btn,
            i18n.tr(
                "L'appli vérifie toute seule de temps en temps et te prévient ici."
            ),
        )
        self.check_lbl = row.hint_label
        if settings.CYBER:
            self.check_btn.hide()
            self.check_lbl.hide()

        about = Card(i18n.tr("À propos"))
        site = button(i18n.tr("Ouvrir le site"))
        site.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SITE_URL)))
        github = button(i18n.tr("GitHub de War3l"))
        github.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(AUTHOR_URL))
        )
        about.add_row(
            "FollowTheLyrics",
            hbox(site, github, stretch=False),
            i18n.tr(
                "Les paroles de ta musique, par-dessus tes jeux. Gratuit et "
                "libre. Créé par War3l."
            ),
        )
        self.ui_slots.register("general.updates", upd)
        self.ui_slots.register("general.about", about)
        return [*cards, upd, about]

    def populate_fonts(self):
        skip = (
            "MDL2",
            "Fluent Icons",
            "Wingdings",
            "Webdings",
            "Marlett",
            "Symbol",
            "Emoji",
            "HoloLens",
            "Segoe Fluent",
            "Bookshelf",
            "MT Extra",
        )
        fams = []
        for f in QFontDatabase.families():
            if QFontDatabase.isPrivateFamily(f) or any(s in f for s in skip):
                continue
            if (
                QFontDatabase.WritingSystem.Latin
                not in QFontDatabase.writingSystems(f)
            ):
                continue
            fams.append(f)
        rec = [f for f in settings.RECOMMENDED_FONTS if f in fams]
        rest = sorted((f for f in fams if f not in rec), key=str.lower)
        self._font_items = []

        def header(text):
            it = QListWidgetItem(text)
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            it.setFont(widgets.ui_font(10, QFont.Weight.Bold))
            it.setForeground(QColor(widgets.DIM))
            it.setData(Qt.ItemDataRole.UserRole + 1, "header")
            self.font_list.addItem(it)

        header(i18n.tr("Recommandées"))
        for f in rec:
            self._add_font_item(f)
        header(i18n.tr("Toutes les polices"))
        for f in rest:
            self._add_font_item(f)

    def _add_font_item(self, fam):
        it = QListWidgetItem(fam)
        f = QFont(fam)
        f.setPixelSize(17)
        it.setFont(f)
        it.setData(Qt.ItemDataRole.UserRole, fam)
        it.setSizeHint(QSize(0, 38))
        self.font_list.addItem(it)
        self._font_items.append(it)

    def filter_fonts(self, text):
        q = text.strip().lower()
        for i in range(self.font_list.count()):
            it = self.font_list.item(i)
            if it is None:
                continue
            if it.data(Qt.ItemDataRole.UserRole + 1) == "header":
                it.setHidden(bool(q))
            else:
                it.setHidden(bool(q) and q not in it.text().lower())

    def on_font(self, cur, _prev):
        if self._building or cur is None:
            return
        fam = cur.data(Qt.ItemDataRole.UserRole)
        if fam:
            self.set("font", fam)

    def on_size(self, v):
        self.size_lbl.setText(f"{v} %")
        if not self.size_slider.isSliderDown() and not self._building:
            self.set("scale", v / 100)

    def refresh_screens(self):
        found = QGuiApplication.screens()
        options = self.app.addons.screen_choices(screens.choices(found), found)
        selected = self.screen_key(options)
        if self.screen_pick is not None:
            self.screen_pick.setParent(None)
            self.screen_pick.deleteLater()
        picker = self.app.addons.screen_picker_widget(
            found, selected, lambda key: self.set("screen", key)
        )
        if picker is None:
            picker = widgets.Segmented(options)
            picker.set_value(selected)
            picker.changed.connect(lambda key: self.set("screen", key))
        self.screen_pick = picker
        box = self.screen_box.layout()
        if box is not None:
            box.addWidget(self.screen_pick)
        many = len(options) > 1
        self.screen_row.setVisible(many)
        if self.screen_sep is not None:
            self.screen_sep.setVisible(many)

    def screen_key(self, options=None):
        wanted = self.app.cfg.get("screen") or ""
        found = QGuiApplication.screens()
        if wanted and wanted not in screens.keys(found):
            if options is None or wanted in options:
                return wanted
            if self.app.addons.screen_layout(found, wanted) is not None:
                return wanted
        return screens.key_of(found, self.app.overlay.chosen_screen())

    def set(self, key, value):
        if self._building:
            return
        if self.app.cfg.get(key) == value:
            return
        self.app.set_cfg(key, value)
        self.sync_from_cfg()
        if key == "glass":
            self.update()

    def _add_slider_row(
        self,
        card,
        key,
        label,
        minimum,
        maximum,
        scale,
        fmt,
        hint=None,
        is_int=False,
    ):
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maximum)
        slider.setFixedWidth(180)
        value_lbl = QLabel()
        value_lbl.setProperty("role", "value")
        value_lbl.setFixedWidth(64)
        value_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        def on_change(raw):
            val = int(raw) if is_int else raw / scale
            shown = val * 100.0 if (not is_int and "%" in fmt) else val
            value_lbl.setText(fmt.format(shown))
            self.set(key, val)

        slider.valueChanged.connect(on_change)
        row = card.add_row(label, hbox(slider, value_lbl, stretch=False), hint)
        self._fx_sliders[key] = (slider, value_lbl, scale, fmt, is_int)
        self._fx_rows[key] = row

    def _add_color_row(self, card, key, label, hint=None):
        btn = button("", "ghost")
        btn.setMinimumWidth(116)
        btn.clicked.connect(lambda _=False, k=key: self._pick_color(k))
        row = card.add_row(label, btn, hint)
        self._fx_colors[key] = btn
        self._fx_rows[key] = row

    def _pick_color(self, key):
        current = QColor(self.app.cfg.get(key, settings.DEFAULTS[key]))
        chosen = QColorDialog.getColor(
            current,
            self,
            i18n.tr("Choisir une couleur"),
            QColorDialog.ColorDialogOption.DontUseNativeDialog,
        )
        if chosen.isValid():
            self.set(key, chosen.name().upper())

    def _reset_appearance(self):
        for key in settings.APPEARANCE_KEYS:
            self.app.set_cfg(key, settings.DEFAULTS[key])
        self.sync_from_cfg()

    def _on_translation_lang(self, index):
        code = self.translation_lang.itemData(index)
        if code:
            self.set("translation_lang", code)

    def sync_from_cfg(self):
        cfg = self.app.cfg
        self._building = True
        try:
            self.mode_cards[cfg["mode"]].setChecked(True)
            self.quick_mode.set_value(cfg["mode"])
            self.position.set_value(cfg["position"])
            self.lyrics_source.set_value(cfg.get("lyrics_source", "auto"))
            tr_lang = cfg.get("translation_lang", "auto")
            idx = self.translation_lang.findData(tr_lang)
            if idx >= 0:
                self.translation_lang.setCurrentIndex(idx)
            tr_on = bool(cfg.get("translation", False))
            self.translation_lang.setEnabled(tr_on)
            self.translation_lang_row.setEnabled(tr_on)
            column = cfg["mode"] in ("classic", "typewriter")
            self.position.setEnabled(column)
            self.position_row.setEnabled(column)
            color_key = cfg["color"]
            for choice in self.app.addons.inline_color_choices():
                if choice["active"]:
                    color_key = (
                        f"addon:{choice['addon_id']}:{choice['setting']}"
                    )
                    break
            self.color_cards.get(
                color_key, self.color_cards[cfg["color"]]
            ).setChecked(True)
            self.style_picker.set_value(cfg["style"])
            self.title_drop.set_value(cfg.get("title_drop", "always"))
            self.home_visualizer_picker.set_value(
                cfg.get("home_visualizer", "bars")
            )
            self.home_visualizer_speed.set_value(
                cfg.get("home_visualizer_speed", "normal")
            )
            self.home_progress_style.set_value(
                cfg.get("home_progress_style", "smooth")
            )
            self.home_progress_time.set_value(
                cfg.get("home_progress_time", "elapsed")
            )
            self.home_speed_row.setEnabled(
                cfg.get("home_visualizer", "bars") != "off"
            )
            self.eq.configure(
                cfg.get("home_visualizer", "bars"),
                cfg.get("home_visualizer_speed", "normal"),
            )
            self.progress.configure(
                cfg.get("home_progress_style", "smooth"),
                cfg.get("home_progress_time", "elapsed"),
            )
            self.style_row.setEnabled(cfg["mode"] != "typewriter")
            self.style_picker.setEnabled(cfg["mode"] != "typewriter")
            self.size_slider.setValue(round(cfg["scale"] * 100))
            self.size_lbl.setText(f"{self.size_slider.value()} %")
            if self.screen_pick is not None and hasattr(
                self.screen_pick, "set_value"
            ):
                self.screen_pick.set_value(self.screen_key())
            for k, t in self.opt.items():
                t.setChecked(bool(cfg.get(k, True)))
            for key, (
                slider,
                value_lbl,
                scale,
                fmt,
                is_int,
            ) in self._fx_sliders.items():
                val = cfg.get(key, settings.DEFAULTS[key])
                raw = int(val) if is_int else round(float(val) * scale)
                slider.blockSignals(True)
                slider.setValue(raw)
                slider.blockSignals(False)
                shown = (
                    int(val)
                    if is_int
                    else (float(val) * 100.0 if "%" in fmt else float(val))
                )
                value_lbl.setText(fmt.format(shown))
            for key, btn in self._fx_colors.items():
                hx = str(cfg.get(key, settings.DEFAULTS[key])).upper()
                btn.setText(f"●  {hx}")
                btn.setStyleSheet(f"color: {hx};")
            group_enabled = {
                "shadow_opacity": bool(cfg.get("shadow_enabled", True)),
                "shadow_blur": bool(cfg.get("shadow_enabled", True)),
                "shadow_offset_x": bool(cfg.get("shadow_enabled", True)),
                "shadow_offset_y": bool(cfg.get("shadow_enabled", True)),
                "shadow_color": bool(cfg.get("shadow_enabled", True)),
                "glow_intensity": bool(cfg.get("glow_enabled", True)),
                "outline_width": bool(cfg.get("outline_enabled", False)),
                "outline_color": bool(cfg.get("outline_enabled", False)),
                "card_blur_radius": bool(cfg.get("card_blur", True)),
                "card_frost": bool(cfg.get("card_blur", True)),
                "card_duration": not bool(cfg.get("card_always", False)),
            }
            for key, enabled in group_enabled.items():
                row = self._fx_rows.get(key)
                if row is not None:
                    row.setEnabled(enabled)
            self.preview.update()
            self.demo.setChecked(self.app.demo)
            self.autostart.setChecked(self.app.startup.enabled())
            self.modern_ui.setChecked(bool(cfg.get("modern_ui", False)))
            self.master.setChecked(not self.app.overlay.user_hidden)
            self.master_state.setText(
                i18n.tr("Affichées")
                if self.master.isChecked()
                else i18n.tr("Masquées")
            )
            self.offset_lbl.setText(f"{cfg['offset']:+.1f} s")
            fam = cfg.get("font")
            for it in self._font_items:
                if it.data(Qt.ItemDataRole.UserRole) == fam:
                    self.font_list.setCurrentItem(it)
                    break
        finally:
            self._building = False
        mode = i18n.tr(settings.MODES[cfg["mode"]][0])
        self.tile_display.set_value(
            f"{mode} · {i18n.tr(settings.POSITIONS[cfg['position']])}"
            if column
            else mode
        )
        self.tile_style.set_value(
            f"{i18n.tr('Album' if color_key == 'album' else 'Blanc' if color_key == 'white' else 'Custom')} · "
            f"{i18n.tr(settings.STYLES[cfg['style']])}"
        )
        self.preview.update()
        for c in list(self.mode_cards.values()) + list(
            self.color_cards.values()
        ):
            c.update()

    def refresh(self):
        if not self.isVisible():
            return
        if self.cyber is not None and self.current == "cyber":
            self.cyber.refresh(self.app.overlay)
        o = self.app.overlay
        self.refresh_sources()
        self.refresh_web()
        t = o.track
        if t is not None:
            self.np_title.setText(t.title)
            self.np_artist.setText(t.artist or "")
            dur = t.duration if 0 < (t.duration or 0) < 4 * 3600 else 0
            self.progress.set_values(o.raw_position(), dur)
            self.state_lbl.setText(
                i18n.tr("En cours") if o.playing else i18n.tr("En pause")
            )
            self.mini.set_track(t.title, t.artist or "", o.cover_img)
        else:
            self.np_title.setText(i18n.tr("Aucune musique"))
            self.np_artist.setText(
                i18n.tr(
                    "Lance un morceau sur Spotify, YouTube Music, Deezer… les "
                    "paroles arrivent toutes seules."
                )
            )
            self.progress.set_values(0, 0)
            self.state_lbl.setText(i18n.tr("En attente"))
            self.mini.set_track(
                i18n.tr("Aucune musique"), i18n.tr("En attente…"), None
            )
        playing = bool(t is not None and o.playing)
        if playing != self.eq.playing:
            self.eq.playing = playing
            self.eq.update()
        if o.cover_img is not self._cover_src:
            self._cover_src = o.cover_img
            self.cover.set_image(o.cover_img)
        badge = o.card_badge().capitalize() if t is not None else ""
        kind = "word" if (o.state == "ok" and o.word_sync) else "line"
        if badge != self.badge.text() or kind != self.badge.property("kind"):
            self.badge.setText(badge)
            self.badge.setProperty("kind", kind)
            badge_style = self.badge.style()
            if badge_style is not None:
                badge_style.unpolish(self.badge)
                badge_style.polish(self.badge)
        self.badge.setVisible(bool(badge))
        txt = o.current_text()
        if o.state == "ok":
            self.lyric.setText(txt or "♪  …")
            line = o.lines[o.cur["idx"]] if (o.cur and o.lines) else None
            sub: list[str] = []
            if line and line.romaji and o.cfg.get("romaji"):
                sub.append(line.romaji)
            if line and line.translation and o.cfg.get("translation"):
                sub.append(line.translation)
            self.lyric_tr.setText("\n".join(sub))
        elif o.state == "loading":
            self.lyric.setText(i18n.tr("Recherche des paroles…"))
            self.lyric_tr.setText("")
        elif o.state == "missing":
            self.lyric.setText(
                i18n.tr("Pas de paroles synchronisées pour ce titre.")
            )
            self.lyric_tr.setText("")
        else:
            self.lyric.setText("—")
            self.lyric_tr.setText("")
        self.lyric_tr.setVisible(bool(self.lyric_tr.text()))
        game = i18n.tr(o.profile.get("nom", o.profile_key) or "Bureau")
        self.profile_lbl.setText(game)
        self.tile_game.set_value(game)
        logo = logos.pixmap(logos.game_key(o.profile_key))
        self.tile_game.set_logo(logo)
        if logo is not None:
            self.game_logo.setPixmap(logo)
        self.game_logo.setVisible(logo is not None)
        if getattr(self.app, "exclusive", False):
            msg = i18n.tr(
                "Plein écran exclusif détecté : les paroles ne peuvent pas "
                "passer "
                "par-dessus le jeu. "
            ) + (self.app.exclusive_tip or "")
            for w in (self.fs_warn, self.fs_warn2):
                w.setText(msg)
                w.show()
        else:
            self.fs_warn.hide()
            self.fs_warn2.hide()
        themed = o.cover_img is not None and t is not None
        accent = QColor(o.accent[0]) if themed else widgets.DEFAULT_ACCENT
        if accent.name() != self._accent_name:
            self.apply_style(accent)
            self.preview.update()
        aura = [
            QColor(c)
            for c in (
                o.accent[:3] if themed and len(o.accent) >= 3 else IDLE_AURA
            )
        ]
        if [c.name() for c in aura] != [c.name() for c in self._aura_to]:
            self._aura_from, self._aura_to = list(self._aura), aura
            widgets.run_anim(self._aura_anim, 0.0, 1.0)

    def _aura_step(self, v):
        self._aura = [
            widgets.mix(a, b, v)
            for a, b in zip(self._aura_from, self._aura_to, strict=False)
        ]
        self.update()

    def glass_on(self):
        return self._glass_ok

    def apply_style(self, accent: QColor):
        self._accent_name = accent.name()
        theme_accent = self.app.addons.theme_accent()
        paint_accent = QColor(theme_accent) if theme_accent else QColor(accent)
        widgets.UI["accent"] = paint_accent
        widgets.UI["ink"] = widgets.ink_for(paint_accent)
        a = paint_accent.name()
        r, g, b = (
            paint_accent.red(),
            paint_accent.green(),
            paint_accent.blue(),
        )
        ink = widgets.UI["ink"].name()
        text, dim = widgets.TEXT, widgets.DIM
        ft = fd = f'"{widgets.font_family()}"'
        self._title_glow.setColor(widgets.alpha(accent, 150))
        edge = "rgba(255,255,255,0.15)"
        line = "rgba(255,255,255,0.30)"
        stylesheet = f"""
            QWidget#Panel, QWidget#Content, QStackedWidget {{
                background: transparent;
            }}
            QScrollArea, QScrollArea > QWidget > QWidget {{
                background: transparent;
            }}
            QLabel {{
                color: {text};
                background: transparent;
            }}
            QToolTip {{
                color: {text};
                background: #1a1a1d;
                border: 1px solid #38383c;
                padding: 4px 8px;
            }}
            QFrame[role="card"] {{
                background: rgba(255,255,255,0.07);
                border: 1px solid {edge};
                border-radius: 26px;
            }}
            QFrame[role="sep"] {{
                background: rgba(255,255,255,0.08);
                border: none;
            }}
            QLabel[role="pagetitle"] {{
                font: 400 38px {fd};
            }}
            QLabel[role="pagehint"] {{
                color: {dim};
                font: 14px {ft};
                padding-bottom: 8px;
            }}
            QLabel[role="cardtitle"] {{
                font: 600 16px {fd};
            }}
            QLabel[role="section"] {{
                color: {dim};
                font: 13px {ft};
            }}
            QLabel[role="rowtitle"] {{
                color: {text};
                font: 500 14px {ft};
            }}
            QLabel[role="rowtitle"]:disabled {{
                color: #66666b;
            }}
            QLabel[role="hint"] {{
                color: {dim};
                font: 12px {ft};
            }}
            QLabel[role="hint"]:disabled {{
                color: #55555a;
            }}
            QLabel[role="empty"] {{
                color: {dim};
                font: 13px {ft};
                padding: 10px 0;
            }}
            QLabel[role="value"] {{
                color: {text};
                font: 500 13px {ft};
            }}
            QLabel[role="bigvalue"] {{
                color: {text};
                font: 400 20px {fd};
            }}
            QLabel[role="nptitle"] {{
                font: 400 32px {fd};
            }}
            QLabel[role="npartist"] {{
                color: {dim};
                font: 15px {ft};
            }}
            QLabel[role="lyric"] {{
                font: 500 20px {fd};
                color: {text};
            }}
            QLabel[role="steptext"] {{
                color: {text};
                font: 14px {ft};
                padding-top: 5px;
            }}
            QLabel[role="step"] {{
                color: {ink};
                background: {a};
                border-radius: 15px;
                font: 600 14px {fd};
            }}
            QLabel[role="badge"] {{
                font: 500 11px {ft};
                padding: 3px 11px;
                min-height: 14px;
                border-radius: 10px;
                color: {text};
                background: transparent;
                border: 1px solid {line};
            }}
            QLabel[role="badge"][kind="word"] {{
                color: {ink};
                background: {a};
                border: 1px solid {a};
            }}
            QPushButton[role="ghost"] {{
                background: transparent;
                color: {text};
                border: 1px solid {line};
                padding: 8px 18px;
                min-height: 18px;
                border-radius: 17px;
                font: 500 13px {ft};
            }}
            QPushButton[role="ghost"]:hover {{
                border-color: rgba(255,255,255,0.55);
                background: rgba(255,255,255,0.10);
            }}
            QPushButton[role="ghost"]:pressed {{
                background: rgba(255,255,255,0.18);
            }}
            QPushButton[role="ghost"]:disabled {{
                color: #66666b;
                border-color: {edge};
            }}
            QPushButton[role="preview_light"] {{
                background: rgba(0,0,0,0.06);
                color: #202026;
                border: 1px solid rgba(0,0,0,0.22);
                padding: 8px 18px;
                min-height: 18px;
                border-radius: 17px;
                font: 500 13px {ft};
            }}
            QPushButton[role="preview_light"]:hover {{
                background: rgba(0,0,0,0.12);
                border-color: rgba(0,0,0,0.34);
            }}
            QPushButton[role="preview_light"]:pressed {{
                background: rgba(0,0,0,0.18);
            }}
            QPushButton[role="round"] {{
                background: transparent;
                color: {text};
                border: 1px solid {line};
                min-width: 38px;
                max-width: 38px;
                min-height: 38px;
                max-height: 38px;
                border-radius: 19px;
                font: 400 18px {fd};
                padding: 0 0 3px 0;
            }}
            QPushButton[role="round"]:hover {{
                background: {a};
                border-color: {a};
                color: {ink};
            }}
            QPushButton[role="link"] {{
                background: transparent;
                color: {dim};
                border: none;
                padding: 6px 8px;
                font: 12px {ft};
            }}
            QPushButton[role="link"]:hover {{
                color: {text};
            }}
            QPushButton[role="main"] {{
                background: {a};
                color: {ink};
                border: none;
                padding: 9px 22px;
                min-height: 18px;
                border-radius: 17px;
                font: 600 13px {ft};
            }}
            QPushButton[role="main"]:hover {{
                background: #ffffff;
            }}
            QPushButton[role="main"]:disabled {{
                background: rgba({r},{g},{b},0.30);
                color: #8a8a90;
            }}
            QFrame[role="update"] {{
                background: rgba(255,255,255,0.10);
                border: 1px solid {line};
                border-radius: 24px;
            }}
            QLineEdit, QComboBox {{
                background: rgba(0,0,0,0.24);
                color: {text};
                border: 1px solid {edge};
                border-radius: 17px;
                min-height: 18px;
                padding: 8px 16px;
                font: 14px {ft};
                selection-background-color: {a};
                selection-color: {ink};
            }}
            QLineEdit:focus, QComboBox:focus {{
                border-color: rgba(255,255,255,0.5);
            }}
            QComboBox::drop-down {{
                border: none;
                width: 24px;
            }}
            QComboBox QAbstractItemView {{
                background: {widgets.SOLID_CARD};
                color: {text};
                border: 1px solid {edge};
                selection-background-color: {a};
                selection-color: {ink};
                outline: 0;
            }}
            QComboBox:disabled {{
                color: {dim};
            }}
            QListWidget {{
                background: rgba(0,0,0,0.24);
                color: {text};
                border: 1px solid {edge};
                border-radius: 20px;
                padding: 8px;
                outline: none;
            }}
            QListWidget::item {{
                padding: 4px 12px;
                border-radius: 12px;
            }}
            QListWidget::item:hover {{
                background: rgba(255,255,255,0.08);
            }}
            QListWidget::item:selected {{
                background: {a};
                color: {ink};
            }}
            QSlider::groove:horizontal {{
                height: 4px;
                background: rgba(255,255,255,0.20);
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background: {a};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {a};
                width: 18px;
                height: 18px;
                margin: -7px 0;
                border-radius: 9px;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
                margin: 2px;
            }}
            QScrollBar::handle:vertical {{
                background: rgba(255,255,255,0.16);
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: rgba(255,255,255,0.30);
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
            QLabel[role="warn"] {{
                color: {text};
                background: rgba(255,255,255,0.08);
                border: 1px solid rgba({r},{g},{b},0.6);
                border-radius: 20px;
                padding: 12px 18px;
                font: 500 13px {ft};
            }}
        """
        self.setStyleSheet(
            stylesheet + "\n" + self.app.addons.theme_stylesheet()
        )
        for w in self.findChildren(QWidget):
            w.update()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        glass = self.glass_on()
        ui = self.app.addons.theme_ui()
        bg = (
            ui.get("background")
            if self.app.addons.theme_feature("background")
            else None
        )
        base = QColor(bg) if bg else QColor(6, 6, 8)
        base.setAlpha(150 if glass else 255)
        if self._can_glass:
            p.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_Source
            )
            p.fillRect(self.rect(), base)
            p.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_SourceOver
            )
        else:
            p.fillRect(self.rect(), QColor(bg) if bg else QColor(widgets.BG))
        w, h = self.width(), self.height()
        aura_colors = (
            ui.get("aura")
            if self.app.addons.theme_feature("background")
            else None
        )
        aura = [QColor(c) for c in aura_colors] if aura_colors else self._aura
        for (cx, cy, radius, strength), col in zip(
            (
                (0.04, -0.05, 0.72, 120),
                (1.02, 0.18, 0.62, 92),
                (0.55, 1.12, 0.70, 84),
            ),
            aura,
            strict=False,
        ):
            glow = QRadialGradient(QPointF(w * cx, h * cy), w * radius)
            glow.setColorAt(0, widgets.alpha(col, strength))
            glow.setColorAt(0.55, widgets.alpha(col, strength * 0.32))
            glow.setColorAt(1, widgets.alpha(col, 0))
            p.fillRect(self.rect(), QBrush(glow))

    def showEvent(self, e):
        super().showEvent(e)
        window = int(self.winId())
        self._windowing.dark_title_bar(window)
        if self._can_glass and (self._own_frame or not self._glass_ok):
            self._glass_ok = self._windowing.enable_backdrop(window)
        self._windowing.color_title_bar(window, TITLE_BAR)
        if self._own_frame:
            self._windowing.prepare_frame(window)
        self.refresh()

    def closeEvent(self, e):
        if getattr(self.app, "quitting", False):
            e.accept()
            return
        e.ignore()
        self.hide()
        try:
            self.app.tray.showMessage(
                "FollowTheLyrics",
                i18n.tr(
                    "Toujours actif. Clique sur l'icône près de l'heure pour "
                    "rouvrir le panneau."
                ),
                widgets.make_icon(),
                2500,
            )
        except Exception:
            logger.debug("closeEvent failed", exc_info=True)
