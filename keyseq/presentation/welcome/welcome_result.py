from dataclasses import dataclass


JIS_LAYOUT_ID = "jis"
JIS_LAYOUT_PATH = "user/keylayout/jis.json"


@dataclass(frozen=True)
class WelcomeLayout:
    layout_id: str
    display_name: str
    path: str = ""
    # macOS receives US/JIS position names; other layouts must use ("win32",).
    platforms: tuple[str, ...] = ("win32", "darwin")


WELCOME_LAYOUTS = (
    WelcomeLayout("us_tkl", "US TKL"),
    WelcomeLayout(JIS_LAYOUT_ID, "JIS", JIS_LAYOUT_PATH),
)
LANGUAGE_LAYOUT_IDS = {"ja": JIS_LAYOUT_ID}


@dataclass(frozen=True)
class WelcomeResult:
    language: str
    layout_id: str
    start: str


def welcome_layouts(platform_key: str) -> tuple[WelcomeLayout, ...]:
    return tuple(layout for layout in WELCOME_LAYOUTS if platform_key in layout.platforms)


def estimate_layout_id(language: str, platform_key: str) -> str:
    layout_id = LANGUAGE_LAYOUT_IDS.get(language, "us_tkl")
    if any(layout.layout_id == layout_id for layout in welcome_layouts(platform_key)):
        return layout_id
    return "us_tkl"


def external_layout_entries(layout_id: str) -> list[dict[str, str]]:
    for layout in WELCOME_LAYOUTS:
        if layout.layout_id == layout_id and layout.path:
            return [{"path": layout.path}]
    return []
