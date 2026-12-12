import ast
import unittest
from pathlib import Path


class FileDialogImportTests(unittest.TestCase):
    def test_tkinter_filedialog_access_uses_wrapper(self):
        root = Path(__file__).resolve().parents[1] / "keyseq"
        wrapper = root / "presentation" / "file_dialog.py"
        commands = {"tk_getOpenFile", "tk_getSaveFile", "tk_chooseDirectory"}
        violations = []
        for path in root.rglob("*.py"):
            if path == wrapper:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    if node.module == "tkinter" and any(
                        alias.name == "filedialog" for alias in node.names
                    ):
                        violations.append(f"{path}:{node.lineno}")
                    elif node.module == "tkinter.filedialog":
                        violations.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Import):
                    if any(alias.name == "tkinter.filedialog" for alias in node.names):
                        violations.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Attribute) and node.attr == "filedialog":
                    violations.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if node.value.lstrip(":") in commands:
                        violations.append(f"{path}:{node.lineno}")
        self.assertEqual(violations, [])
