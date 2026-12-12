"""モーダルウィンドウの公開 API。"""

from . import state
from .modal import (
    app_minimized,
    clear_closed_unchosen,
    close_with_original,
    closed_unchosen,
    enter_file_dialog,
    enter_message_box,
    file_dialog_open,
    front_modal,
    grab_modal,
    innermost_modal,
    is_modal_active,
    last_input,
    leave_file_dialog,
    leave_message_box,
    mark_closed_unchosen,
    mark_grab_delegate,
    message_box_open,
    present_innermost,
    protect_close,
    resolve_grab_holder,
    set_modal_front_listener,
    set_modal_presence_listener,
    window_alive,
)
from .minimize_custody import (
    install_minimize_grab_custody,
    is_app_foreground,
    is_own_process_foreground,
)
