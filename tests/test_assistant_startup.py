"""Regresión del arranque: preparar el modelo una vez y no repetir el splash."""
from pathlib import Path
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
STARTUP = SOURCE.split("async function smePrepareLocalAssistantAtStartup()", 1)[1].split(
    "void smePrepareLocalAssistantAtStartup();", 1
)[0]


class AssistantStartupTests(unittest.TestCase):
    def test_existing_verified_model_skips_setup_screen(self):
        self.assertIn('id="smeStartupScreen" hidden', SOURCE)
        status_check = STARTUP.index("const current=await SmeLocalModel.status()")
        installed_branch = STARTUP.index("if(current&&current.installed)")
        show_screen = STARTUP.index("if(screen)screen.hidden=false")
        self.assertLess(status_check, installed_branch)
        self.assertLess(installed_branch, show_screen)
        branch = STARTUP[installed_branch:show_screen]
        self.assertIn("finish()", branch)
        self.assertIn("void SmeLocalModel.load().catch", branch)
        self.assertNotIn("await SmeLocalModel.load()", branch)

    def test_first_install_downloads_verifies_and_loads_before_entering_app(self):
        self.assertIn("await SmeLocalModel.ensureModel()", STARTUP)
        self.assertIn("await SmeLocalModel.load()", STARTUP)
        self.assertIn("No pudimos preparar la inteligencia local", STARTUP)
        self.assertIn("smePrepareLocalAssistantAtStartup()", STARTUP)

    def test_model_is_checked_before_any_download_and_retry_is_available(self):
        self.assertLess(STARTUP.index("SmeLocalModel.status()"), STARTUP.index("SmeLocalModel.ensureModel()"))
        self.assertIn("retry.onclick", STARTUP)
        self.assertIn("proceed.onclick=finish", STARTUP)


if __name__ == "__main__":
    unittest.main(verbosity=2)
