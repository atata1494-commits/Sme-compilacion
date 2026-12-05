"""Regresión: el asistente debe resolver herramientas mediante el registro central."""
from pathlib import Path
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")


class AssistantToolRegistryTests(unittest.TestCase):
    def test_registry_has_only_declared_local_tools(self):
        for tool in (
            "get_workshop_status",
            "get_approved_knowledge",
            "open_module",
            "prepare_budget_draft",
        ):
            self.assertIn(tool + ":{", SOURCE)

    def test_workshop_status_intent_uses_permission_checked_registry(self):
        self.assertIn("smeAssistantInvokeTool('get_workshop_status')", SOURCE)
        self.assertIn("module:'any_operational'", SOURCE)
        self.assertIn("no_operational_module_permitted", SOURCE)

    def test_budget_draft_uses_registry_and_remains_unsaved(self):
        self.assertIn("smeAssistantInvokeTool('prepare_budget_draft',{raw})", SOURCE)
        self.assertIn("Todavía no guardé nada.", SOURCE)

    def test_approved_knowledge_uses_registry(self):
        self.assertIn("smeAssistantInvokeTool('get_approved_knowledge',{query:raw})", SOURCE)
        self.assertIn("smeAssistantApprovedKnowledge()", SOURCE)

    def test_unknown_or_unauthorized_tools_are_rejected(self):
        self.assertIn("unknown_tool", SOURCE)
        self.assertIn("permission_denied", SOURCE)
        self.assertIn("if(!tool||!permission.allowed)", SOURCE)

    def test_tool_results_have_uniform_metadata_and_error_shape(self):
        self.assertIn("function smeAssistantToolResult(toolName,tool,values={})", SOURCE)
        for field in ("tool:toolName", "ok:!!values.ok", "data:values.ok?values.data:null",
                      "error:values.ok?null:", "requiresConfirmation:!!values.requiresConfirmation",
                      "readOnly:!!(tool&&tool.readOnly)", "source:'local'", "timestamp:new Date().toISOString()"):
            self.assertIn(field, SOURCE)

    def test_tool_executor_wraps_success_failure_and_confirmation(self):
        self.assertIn("smeAssistantToolResult(toolName,tool,{ok:true,data:tool.run(args)})", SOURCE)
        self.assertIn("smeAssistantToolResult(toolName,tool,{ok:false,error:'tool_execution_failed'})", SOURCE)
        self.assertIn("requiresConfirmation:true", SOURCE)

    def test_no_write_tool_is_registered(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantToolPermission", 1)[0]
        self.assertNotIn("save_", registry)
        self.assertNotIn("delete_", registry)
        self.assertNotIn("requiresConfirmation:true", registry)


if __name__ == "__main__":
    unittest.main(verbosity=2)
