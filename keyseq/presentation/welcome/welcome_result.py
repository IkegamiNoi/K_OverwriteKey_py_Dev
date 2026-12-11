from dataclasses import dataclass


JIS_LAYOUT_ID = "jis"
JIS_LAYOUT_PATH = "user/keylayout/jis.json"


@dataclass(frozen=True)
class WelcomeLayout:
    layout_id: str
    display_name: str
    path: str = ""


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


def estimate_layout_id(language: str) -> str:
    return LANGUAGE_LAYOUT_IDS.get(language, "us_tkl")


def external_layout_entries(layout_id: str) -> list[dict[str, str]]:
    for layout in WELCOME_LAYOUTS:
        if layout.layout_id == layout_id and layout.path:
            return [{"path": layout.path}]
    return []
