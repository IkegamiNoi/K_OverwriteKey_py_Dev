import logging
import os
from tkinter import messagebox

from keyseq.infrastructure.os_backend import get_backend
from keyseq.infrastructure.os_backend.contracts import InstanceLockStatus
from keyseq.presentation.app import App
from keyseq.presentation.config_paths import resolve_config_root
from keyseq.presentation.already_running import show_already_running
from keyseq.shared.i18n import tr

APP_USER_MODEL_ID = "K-KeyBridge.app"


def main() -> None:
    backend = get_backend()
    backend.app.apply_process_identity(APP_USER_MODEL_ID)
    config_root = resolve_config_root(backend.app)
    instance_lock = backend.app.acquire_instance_lock(config_root / "instance.lock")
    if instance_lock.status is InstanceLockStatus.HELD_ELSEWHERE:
        show_already_running(config_root)
        return
    if instance_lock.status is InstanceLockStatus.UNAVAILABLE:
        logging.getLogger(__name__).warning("Instance lock unavailable: %s", config_root)
    startup_cwd = os.getcwd()
    try:
        app = App(first_launch_welcome=True)
        app.mainloop()
        backend.ime.finish_own_open_switch()  # 窓が無くなった正常終了後に入力ソースの切替を済ませる。
    finally:
        instance_lock.release()
    if app.restart_requested:
        error = get_backend().app.relaunch(startup_cwd)
        if error is not None:
            messagebox.showerror(
                tr("dialog.language_restart.title"),
                tr("dialog.language_restart.failed", error=error),
            )


if __name__ == "__main__":
    main()

