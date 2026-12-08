"""Regresión del formato de conversación enviado al modelo Qwen local."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "scripts" / "templates" / "SmeLocalModelPlugin.java.template").read_text(encoding="utf-8")


class LocalModelPromptTests(unittest.TestCase):
    def test_prompt_uses_real_newlines_in_system_and_user_messages(self):
        self.assertIn('prompt.append("<|im_start|>system\\n")', TEMPLATE)
        self.assertIn('.append("\\n<|im_end|>\\n");', TEMPLATE)
        self.assertNotIn('system\\\\n', TEMPLATE)

    def test_qwen_no_think_mode_is_attached_to_the_user_turn(self):
        user_turn = TEMPLATE.split('String message = request.optString("userMessage", requestText);', 1)[1]
        self.assertIn('.append("\\n/no_think\\n<|im_end|>', user_turn)

    def test_assistant_output_removes_internal_thinking_tags(self):
        sanitizer = TEMPLATE.split("private static String sanitizeAssistantAnswer", 1)[1].split("private static JSObject progressPayload", 1)[0]
        self.assertIn('<think>', sanitizer)
        self.assertIn('replaceAll("(?is)<think>.*?</think>", "")', sanitizer)


class LocalModelBackgroundDownloadTests(unittest.TestCase):
    def test_model_download_uses_android_download_manager_and_persistent_id(self):
        self.assertIn("DownloadManager manager", TEMPLATE)
        self.assertIn('getSharedPreferences("sme_local_model"', TEMPLATE)
        self.assertIn('putLong("download_id", downloadId)', TEMPLATE)
        self.assertIn("setDestinationInExternalFilesDir", TEMPLATE)
        self.assertIn("Puede continuar en segundo plano", TEMPLATE)

    def test_existing_download_is_reused_and_progress_is_reported(self):
        self.assertIn('getLong("download_id", -1L)', TEMPLATE)
        self.assertIn("manager.query(new DownloadManager.Query().setFilterById(downloadId))", TEMPLATE)
        self.assertIn('notifyListeners("downloadProgress"', TEMPLATE)
        self.assertIn("manager.remove(downloadId)", TEMPLATE)

    def test_model_is_verified_before_installing_into_private_storage(self):
        self.assertIn("MODEL_SHA256.equals(sha256(temporary))", TEMPLATE)
        self.assertIn("temporary.renameTo(destination)", TEMPLATE)
        self.assertIn("getFilesDir()", TEMPLATE)


class LocalModelConversationCapacityTests(unittest.TestCase):
    def test_native_context_window_matches_assistant_conversation_budget(self):
        self.assertIn("nativeLoad(file.getAbsolutePath(), 3072, 3)", TEMPLATE)
        self.assertIn('result.put("contextTokens", 3072)', TEMPLATE)



if __name__ == "__main__":
    unittest.main(verbosity=2)
