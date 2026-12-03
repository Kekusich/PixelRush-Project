import flet as ft


COLOR_BG_TOP = "#FFD5A1"
COLOR_BG_BOTTOM = "#FF7B7B"
COLOR_SURFACE = "#FFD1A1"
COLOR_DARK = "#4A2535"
COLOR_LIGHT_DARK = "#7A5A65"

COLOR_ERROR = "#C62828"
COLOR_SUCCESS = "#2B9931"
COLOR_ACCENT = "#E04E4E"

PAGE_GRADIENT = ft.LinearGradient(
    begin=ft.Alignment.TOP_LEFT,
    end=ft.Alignment.BOTTOM_RIGHT,
    colors=[COLOR_BG_TOP, COLOR_BG_BOTTOM],
)


def setup_page_theme(page: ft.Page):
    page.title = "PixelRush"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.bgcolor = ft.Colors.TRANSPARENT
    page.fonts = {
        "Montserrat": (
            "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf"
        ),
    }
    page.theme = ft.Theme(
        font_family="Montserrat",
        page_transitions=ft.PageTransitionsTheme(
            android=ft.PageTransitionTheme.NONE,
            ios=ft.PageTransitionTheme.NONE,
            linux=ft.PageTransitionTheme.NONE,
            macos=ft.PageTransitionTheme.NONE,
            windows=ft.PageTransitionTheme.NONE,
        ),
    )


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


def base_card(content: ft.Control, width: int = 600, padding=None) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=COLOR_SURFACE,
        border_radius=16,
        padding=padding or ft.Padding.all(24),
        max_width=width,
        shadow=ft.BoxShadow(
            blur_radius=20,
            color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK),
            offset=ft.Offset(0, 10),
        ),
    )


def avatar(size: int = 96, text: str = "Нет аватара", image_src: str = None) -> ft.Container:
    if image_src:
        return ft.Container(
            content=ft.Image(
                src=image_src,
                width=size,
                height=size,
                fit=ft.BoxFit.COVER,
                border_radius=999,
            ),
            width=size,
            height=size,
            border_radius=999,
            bgcolor=ft.Colors.WHITE,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )
    return ft.Container(
        content=ft.Text(
            text,
            size=13,
            color=COLOR_LIGHT_DARK,
            text_align=ft.TextAlign.CENTER,
        ),
        width=size,
        height=size,
        bgcolor=ft.Colors.WHITE,
        border_radius=999,
        alignment=ft.Alignment.CENTER,
        padding=ft.Padding.all(10),
    )


def info_row(label: str, value_control: ft.Control) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Text(label, size=16, weight=ft.FontWeight.W_500, color=COLOR_LIGHT_DARK),
                value_control,
            ],
            spacing=24,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
    )


def info_list(rows: list[ft.Control]) -> ft.Container:
    children = []
    for index, row in enumerate(rows):
        if index:
            children.append(
                ft.Divider(height=1, thickness=1, color=ft.Colors.with_opacity(0.12, COLOR_DARK))
            )
        children.append(row)
    return base_card(
        ft.Column(children, spacing=0),
        width=960,
        padding=ft.Padding.symmetric(vertical=8),
    )


def header(title: str = "PixelRush", right_controls: list[ft.Control] = None):
    return ft.Row(
        [
            ft.Text(title, size=26, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
            ft.Row(right_controls or [], spacing=12),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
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