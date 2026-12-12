import flet as ft


COLOR_BG_TOP = "#FFD5A1"
COLOR_BG_BOTTOM = "#FF7B7B"
COLOR_SURFACE = "#FFD1A1"
COLOR_DARK = "#4A2535"
COLOR_LIGHT_DARK = "#7A5A65"

COLOR_ERROR = "#C62828"
COLOR_SUCCESS = "#2B9931"

COLOR_CANVAS_BG = "#E2E5E9"
COLOR_CANVAS_BORDER = "#4A2535"

# Палитра страниц кланов (по HTML-прототипам)
CLAN_DARK = "#562747"
CLAN_ACCENT = "#8F3858"
CLAN_LIGHT = "#6B2A4E"
CLAN_SURFACE = "#FFC59E"
CLAN_HOVER = "#FFD9BE"
CLAN_INPUT_BG = "#FFF3E9"
CLAN_HINT = "#AD4161"

PAGE_GRADIENT = ft.LinearGradient(
    begin=ft.Alignment.TOP_LEFT,
    end=ft.Alignment.BOTTOM_RIGHT,
    colors=[COLOR_BG_TOP, COLOR_BG_BOTTOM],
)

CLAN_GRADIENT = ft.LinearGradient(
    begin=ft.Alignment.TOP_LEFT,
    end=ft.Alignment.BOTTOM_RIGHT,
    colors=["#FFC59E", "#FF9F9A", "#E66277"],
)

SECTION_LABEL_SPACING = 1.2


def setup_page_theme(page: ft.Page):
    page.title = "PixelRush"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.bgcolor = ft.Colors.TRANSPARENT

    page.fonts = {
        "ComicSans": "fonts/comic.ttf",
    }

    theme = ft.Theme(
        font_family="ComicSans",
        page_transitions=ft.PageTransitionsTheme(
            android=ft.PageTransitionTheme.NONE,
            ios=ft.PageTransitionTheme.NONE,
            linux=ft.PageTransitionTheme.NONE,
            macos=ft.PageTransitionTheme.NONE,
            windows=ft.PageTransitionTheme.NONE,
        ),
    )
    page.theme = theme
    page.dark_theme = theme

def page_wrapper(content: ft.Control) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [content],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        gradient=PAGE_GRADIENT,
        alignment=ft.Alignment.CENTER,
        expand=True,
        padding=ft.Padding.all(20),
    )

def primary_button(text: str, on_click, width: int = None, disabled: bool = False) -> ft.Container:
    return ft.Container(
        content=ft.Text(text, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=16),
        bgcolor=COLOR_DARK,
        padding=ft.Padding.symmetric(horizontal=24, vertical=12),
        border_radius=8,
        on_click=on_click,
        max_width=width,
        disabled=disabled,
        alignment=ft.Alignment.CENTER,
        ink=True,
    )

def text_button(text: str, on_click) -> ft.TextButton:
    return ft.TextButton(
        content=ft.Text(text, color=COLOR_DARK, weight=ft.FontWeight.W_600, size=14),
        on_click=on_click,
    )

def nav_button(text: str, on_click, icon: str = None) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                *([ft.Icon(icon, color=ft.Colors.WHITE, size=18)] if icon else []),
                ft.Text(text, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600, size=15),
            ],
            spacing=8,
        ),
        bgcolor=COLOR_DARK,
        padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        border_radius=10,
        on_click=on_click,
        ink=True,
    )

def message_banner(text: str, color: str = COLOR_ERROR) -> ft.Container:
    return ft.Container(
        content=ft.Text(text, color=color, size=13),
        bgcolor=ft.Colors.with_opacity(0.08, color),
        border_radius=8,
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
    )

def base_card(content: ft.Control, width: int = 600) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=COLOR_SURFACE,
        border_radius=16,
        padding=ft.Padding.all(24),
        max_width=width,
        shadow=ft.BoxShadow(
            blur_radius=20,
            color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK),
            offset=ft.Offset(0, 10),
        ),
    )

def header(title: str, right_controls: list[ft.Control] | None = None, on_title_click=None) -> ft.Row:
    title_control: ft.Control = ft.Text(title, size=28, weight=ft.FontWeight.BOLD, color=COLOR_DARK)
    if on_title_click is not None:
        title_control = ft.Container(content=title_control, on_click=on_title_click)

    return ft.Row(
        [
            title_control,
            ft.Container(expand=True),
            *(right_controls or []),
        ],
        spacing=12,
        height=44,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

def styled_input(
    label: str,
    hint: str = "",
    password: bool = False,
    multiline: bool = False,
    value: str = "",
    on_change=None,
    on_submit=None,
) -> ft.Column:
    return ft.Column(
        [
            ft.Text(label, color=COLOR_DARK, weight=ft.FontWeight.W_600, size=14),
            ft.TextField(
                value=value,
                hint_text=hint,
                password=password,
                can_reveal_password=password,
                multiline=multiline,
                min_lines=3 if multiline else 1,
                max_lines=5 if multiline else 1,
                on_change=on_change,
                on_submit=on_submit,
                expand=True,
                bgcolor=ft.Colors.WHITE,
                border=ft.OutlineInputBorder(
                    side=ft.BorderSide(width=0, color=ft.Colors.TRANSPARENT),
                    border_radius=8,
                ),
                color=COLOR_DARK,
                cursor_color=COLOR_DARK,
                hint_style=ft.TextStyle(color=ft.Colors.BLACK_38),
                content_padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            ),
        ],
        spacing=5,
    )

def section_label(text: str) -> ft.Text:
    return ft.Text(
        text.upper(),
        size=11,
        weight=ft.FontWeight.W_700,
        color=COLOR_LIGHT_DARK,
        style=ft.TextStyle(letter_spacing=SECTION_LABEL_SPACING),
    )


def tool_button(
    label: str, icon: str, active: bool, on_click, width: int | None = None
) -> ft.Container:
    fg = ft.Colors.WHITE if active else COLOR_DARK
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(icon, size=18, color=fg),
                ft.Text(label, size=14, weight=ft.FontWeight.W_600, color=fg),
            ],
            spacing=8,
        ),
        width=width,
        bgcolor=COLOR_DARK if active else COLOR_SURFACE,
        border_radius=10,
        padding=ft.Padding.symmetric(horizontal=14, vertical=11),
        animate=ft.Animation(180, ft.AnimationCurve.EASE_IN_OUT),
        on_click=on_click,
        ink=True,
    )


def zoom_button(icon: str, tooltip: str, on_click) -> ft.Container:
    return ft.Container(
        content=ft.Icon(icon, size=20, color=ft.Colors.WHITE),
        width=44,
        height=44,
        bgcolor=COLOR_DARK,
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        tooltip=tooltip,
        on_click=on_click,
        ink=True,
        shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.15, ft.Colors.BLACK)),
    )


def value_badge(
    text: str, icon: str = None, on_click=None, tooltip: str = None
) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                *([ft.Icon(icon, size=16, color=COLOR_DARK)] if icon else []),
                ft.Text(text, size=13, weight=ft.FontWeight.W_700, color=COLOR_DARK),
            ],
            spacing=6,
        ),
        height=44,
        bgcolor=COLOR_SURFACE,
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=12, vertical=0),
        alignment=ft.Alignment.CENTER,
        on_click=on_click,
        tooltip=tooltip,
        ink=on_click is not None,
    )


def color_swatch(
    color: str, selected: bool, on_click, size: int = 38
) -> ft.Container:
    return ft.Container(
        width=size,
        height=size,
        bgcolor=color,
        border_radius=6,
        border=(
            ft.Border.all(3, COLOR_DARK)
            if selected
            else ft.Border.all(1, ft.Colors.with_opacity(0.18, COLOR_DARK))
        ),
        scale=1.08 if selected else 1.0,
        animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        on_click=on_click,
        ink=True,
        shadow=ft.BoxShadow(blur_radius=3, color=ft.Colors.with_opacity(0.12, ft.Colors.BLACK)),
    )

def surface_panel(
    content: ft.Control,
    padding: ft.Padding | int = 20,
    radius: int = 16,
) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=COLOR_SURFACE,
        border_radius=radius,
        padding=padding,
        shadow=ft.BoxShadow(
            blur_radius=18,
            color=ft.Colors.with_opacity(0.09, ft.Colors.BLACK),
            offset=ft.Offset(0, 8),
        ),
    )

def compact_button(text: str, on_click, disabled: bool = False) -> ft.Container:
    return ft.Container(
        content=ft.Text(text, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=13),
        bgcolor=COLOR_LIGHT_DARK if disabled else COLOR_DARK,
        padding=ft.Padding.symmetric(horizontal=18, vertical=8),
        border_radius=8,
        on_click=None if disabled else on_click,
        disabled=disabled,
        ink=not disabled,
    )

def styled_dropdown(
    value: str,
    options: list[ft.dropdown.Option],
    on_select,
    width: int = 175,
) -> ft.Dropdown:
    return ft.Dropdown(
        value=value,
        options=options,
        on_select=on_select,
        width=width,
        text_size=13,
        color=COLOR_DARK,
        bgcolor=ft.Colors.WHITE,
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                width=1, color=ft.Colors.with_opacity(0.15, COLOR_DARK)
            ),
            border_radius=8,
        ),
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=6),
    )

def clan_button(
    text: str,
    on_click,
    bgcolor: str = CLAN_DARK,
    hover_bgcolor: str = CLAN_ACCENT,
    padding: ft.Padding | None = None,
    disabled: bool = False,
) -> ft.Container:
    return ft.Container(
        content=ft.Text(
            text,
            color=ft.Colors.WHITE,
            weight=ft.FontWeight.W_600,
            size=15,
        ),
        bgcolor=CLAN_LIGHT if disabled else bgcolor,
        padding=padding or ft.Padding.symmetric(horizontal=20, vertical=12),
        border_radius=8,
        on_click=None if disabled else on_click,
        disabled=disabled,
        ink=not disabled,
    )

def clan_topbar(right_controls: list[ft.Control], on_home) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Text(
                        "PixelRush",
                        size=32,
                        weight=ft.FontWeight.W_800,
                        color=CLAN_DARK,
                    ),
                    on_click=on_home,
                    ink=True,
                ),
                ft.Row(right_controls or [], spacing=16),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        max_width=960,
    )

def clan_page(route: str, controls: list[ft.Control]) -> ft.View:
    return ft.View(
        route=route,
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            ft.Container(
                content=ft.Column(
                    controls,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    expand=True,
                    scroll=ft.ScrollMode.AUTO,
                ),
                gradient=CLAN_GRADIENT,
                expand=True,
                padding=ft.Padding.all(32),
            )
        ],
    )

def clan_card(content: ft.Control, max_width: int = 960, padding: ft.Padding | int = 28) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=CLAN_SURFACE,
        border_radius=16,
        padding=padding,
        max_width=max_width,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color=ft.Colors.with_opacity(0.25, CLAN_DARK),
            offset=ft.Offset(0, 8),
        ),
    )

def clan_row_divider() -> ft.Divider:
    return ft.Divider(
        height=1,
        thickness=1,
        color=ft.Colors.with_opacity(0.15, CLAN_DARK),
    )

def clan_input(
    label: str,
    hint: str = "",
    multiline: bool = False,
    value: str = "",
    on_change=None,
    on_submit=None,
    max_length: int | None = None,
) -> ft.Column:
    return ft.Column(
        [
            ft.Text(label, color=CLAN_DARK, weight=ft.FontWeight.W_500, size=16),
            ft.TextField(
                value=value,
                hint_text=hint,
                hint_style=ft.TextStyle(
                    color=ft.Colors.with_opacity(0.6, CLAN_HINT)
                ),
                multiline=multiline,
                min_lines=5 if multiline else 1,
                max_lines=8 if multiline else 1,
                max_length=max_length,
                on_change=on_change,
                on_submit=on_submit,
                expand=True,
                bgcolor=CLAN_INPUT_BG,
                border_width=1,
                border_color=ft.Colors.TRANSPARENT,
                focused_border_width=1,
                focused_border_color=CLAN_DARK,
                border_radius=8,
                color=CLAN_DARK,
                cursor_color=CLAN_DARK,
                content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            ),
        ],
        spacing=8,
    )