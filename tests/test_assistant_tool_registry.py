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
        self.assertIn("if(!permission.allowed)", SOURCE)
        self.assertIn("unknown_tool", SOURCE)

    def test_tool_results_have_uniform_metadata_and_error_shape(self):
        self.assertIn("function smeAssistantToolResult(toolName,tool,values={})", SOURCE)
        for field in ("tool:toolName", "ok:!!values.ok", "data:values.ok?values.data:null",
                      "error:values.ok?null:", "requiresConfirmation:!!values.requiresConfirmation",
                      "readOnly:!!(tool&&tool.readOnly)", "source:'local'", "timestamp:new Date().toISOString()"):
            self.assertIn(field, SOURCE)

    def test_tool_executor_wraps_success_failure_and_confirmation(self):
        self.assertIn("smeAssistantToolResult(toolName,tool,{ok:true,data:tool.run(safeArgs)})", SOURCE)
        self.assertIn("smeAssistantToolResult(toolName,tool,{ok:false,error:'tool_execution_failed'})", SOURCE)
        self.assertIn("requiresConfirmation:true", SOURCE)

    def test_tool_arguments_are_validated_before_permissions_and_execution(self):
        self.assertIn("function smeAssistantValidateToolArgs(toolName,args)", SOURCE)
        self.assertIn("const validation=smeAssistantValidateToolArgs(toolName,args)", SOURCE)
        self.assertIn("if(!validation.valid)", SOURCE)
        self.assertIn("const safeArgs=validation.args||{}", SOURCE)
        self.assertIn("tool.run(safeArgs)", SOURCE)

    def test_module_navigation_rejects_unknown_modules_and_actions(self):
        self.assertIn("SME_ASSISTANT_MODULES.some(module=>module.key===args.key)", SOURCE)
        self.assertIn("action!=='view'&&action!=='create'", SOURCE)
        self.assertIn("invalid_module_action", SOURCE)

    def test_text_arguments_have_type_and_length_limits(self):
        self.assertIn("typeof args.query!=='string'", SOURCE)
        self.assertIn("args.query.length>500", SOURCE)
        self.assertIn("typeof args.raw!=='string'", SOURCE)
        self.assertIn("args.raw.length>1200", SOURCE)
        self.assertIn("invalid_budget_request", SOURCE)

    def test_navigation_rechecks_permissions_and_reports_failure(self):
        self.assertIn("function smeAssistantNavigate(key,action='view')", SOURCE)
        self.assertIn("if(!smeAssistantCan(key,action))", SOURCE)
        self.assertIn("return {ok:false,error:'permission_denied'}", SOURCE)
        self.assertIn("return {ok:true,navigatedTo:key,action}", SOURCE)

    def test_reception_creation_requires_all_related_permissions(self):
        self.assertIn("smeAssistantCan('recepciones','edit')&&smeAssistantCan('trabajos','edit')&&smeAssistantCan('presupuestos','edit')", SOURCE)
        self.assertIn("return {ok:false,error:'reception_permissions_incomplete'}", SOURCE)

    def test_module_navigation_is_read_only(self):
        self.assertIn("open_module:{description:'Abrir un módulo habilitado para el usuario.',permission:{module:'dynamic',action:'view'},readOnly:true", SOURCE)

    def test_no_write_tool_is_registered(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantToolPermission", 1)[0]
        self.assertNotIn("save_", registry)
        self.assertNotIn("delete_", registry)
        self.assertNotIn("requiresConfirmation:true", registry)


    def test_tool_argument_allowlists_reject_extra_fields(self):
        validator = SOURCE.split("function smeAssistantValidateToolArgs", 1)[1].split("function smeAssistantToolPermission", 1)[0]
        self.assertIn("const only=(allowed)=>keys.every(key=>allowed.includes(key))", validator)
        self.assertIn("only([])?{valid:true}", validator)
        self.assertIn("!only(['query'])", validator)
        self.assertIn("!only(['key','action'])", validator)
        self.assertIn("!only(['raw'])", validator)

    def test_tool_execution_checks_arguments_and_permissions_before_running(self):
        executor = SOURCE.split("function smeAssistantInvokeTool", 1)[1].split("function smeAssistantClassifyIntent", 1)[0]
        validation_pos = executor.index("smeAssistantValidateToolArgs(toolName,args)")
        permission_pos = executor.index("smeAssistantToolPermission(toolName,safeArgs)")
        run_pos = executor.index("tool.run(safeArgs)")
        self.assertLess(validation_pos, permission_pos)
        self.assertLess(permission_pos, run_pos)
        self.assertIn("if(!validation.valid)", executor)
        self.assertIn("if(!permission.allowed)", executor)

    def test_registry_contains_only_known_read_or_temporary_actions(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantValidateToolArgs", 1)[0]
        expected = ("get_workshop_status", "get_approved_knowledge", "open_module", "prepare_budget_draft", "prepare_task_draft")
        for tool in expected:
            self.assertIn(tool + ":{", registry)
        self.assertEqual(registry.count(":{description:"), 5)
        self.assertIn("borrador temporal de presupuesto sin guardarlo", registry)
        self.assertIn("if(tool.requiresConfirmation)return", SOURCE)


    def test_action_proposals_are_memory_only_and_session_bound(self):
        self.assertIn("let smeAssistantSessionToken=newRecordId()", SOURCE)
        self.assertIn("let smeAssistantPendingActionProposals=new Map()", SOURCE)
        self.assertIn("function smeAssistantInvalidatePendingActions", SOURCE)
        self.assertIn("smeAssistantPendingActionProposals.clear()", SOURCE)
        self.assertIn("sessionToken:smeAssistantSessionToken", SOURCE)
        self.assertIn("userId:String(smeCurrentUser.id)", SOURCE)
        self.assertIn("smeAssistantInvalidatePendingActions('login')", SOURCE)
        self.assertIn("smeAssistantInvalidatePendingActions('logout')", SOURCE)
        self.assertIn("smeAssistantInvalidatePendingActions('account_switch')", SOURCE)

    def test_confirmation_is_single_use_expiring_and_rechecks_permissions(self):
        confirm = SOURCE.split("function smeAssistantConfirmActionProposal", 1)[1].split("function smeAssistantToolResult", 1)[0]
        consume = confirm.index("smeAssistantPendingActionProposals.delete(proposalId)")
        execute = confirm.index("tool.run(safeArgs)")
        self.assertLess(consume, execute)
        self.assertIn("proposal.sessionToken!==smeAssistantSessionToken", confirm)
        self.assertIn("proposal.userId!==String(smeCurrentUser.id)", confirm)
        self.assertIn("Date.now()>proposal.expiresAt", confirm)
        self.assertIn("smeAssistantValidateToolArgs(proposal.tool,proposal.args)", confirm)
        self.assertIn("smeAssistantToolPermission(proposal.tool,safeArgs)", confirm)
        self.assertIn("if(!permission.allowed)", confirm)

    def test_no_current_tool_can_create_a_mutating_proposal(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantValidateToolArgs", 1)[0]
        self.assertNotIn("requiresConfirmation:true", registry)
        self.assertIn("if(!tool||tool.readOnly||!tool.requiresConfirmation", SOURCE)
        self.assertIn("tool_not_proposable", SOURCE)


    def test_action_proposal_ui_uses_text_content_and_explicit_controls(self):
        renderer = SOURCE.split("function smeAssistantRenderActionProposal", 1)[1].split("function smeAssistantCreateActionProposal", 1)[0]
        self.assertIn("description.textContent=proposal.summary", renderer)
        self.assertIn("dataset.assistantProposalCancel", renderer)
        self.assertIn("dataset.assistantProposalConfirm", renderer)
        self.assertIn("role','group'", renderer)
        self.assertNotIn("innerHTML", renderer)

    def test_proposal_controls_are_explicitly_handled_and_cancellation_removes_proposal(self):
        cancel = SOURCE.split("function smeAssistantCancelActionProposal", 1)[1].split("function smeAssistantRenderActionProposal", 1)[0]
        self.assertIn("smeAssistantPendingActionProposals.delete(proposalId)", cancel)
        self.assertIn("card?.remove()", cancel)
        init = SOURCE.split("function smeAssistantInit()", 1)[1].split("function smeShowContextHelp", 1)[0]
        self.assertIn("data-assistant-proposal-cancel", init)
        self.assertIn("data-assistant-proposal-confirm", init)
        self.assertIn("smeAssistantConfirmActionProposal", init)

    def test_proposal_creation_renders_only_after_storage_in_session_memory(self):
        create = SOURCE.split("function smeAssistantCreateActionProposal", 1)[1].split("function smeAssistantConfirmActionProposal", 1)[0]
        self.assertLess(create.index("smeAssistantPendingActionProposals.set"), create.index("smeAssistantRenderActionProposal"))


    def test_task_draft_is_temporary_validated_and_never_persisted(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantValidateToolArgs", 1)[0]
        self.assertIn("prepare_task_draft:", registry)
        self.assertIn("permission:{module:'tareas',action:'edit'}", registry)
        self.assertIn("readOnly:true,requiresConfirmation:false", registry)
        validator = SOURCE.split("function smeAssistantValidateToolArgs", 1)[1].split("function smeAssistantToolPermission", 1)[0]
        self.assertIn("invalid_task_title", validator)
        self.assertIn("invalid_task_fields", validator)
        helper = SOURCE.split("function smeAssistantPrepareTaskDraft", 1)[1].split("function smeAssistantInvokeTool", 1)[0]
        self.assertIn("persisted:false", helper)
        self.assertIn("responsibleUserId:null", helper)
        self.assertNotIn("db.tareas.push", helper)
        self.assertNotIn("save()", helper)

    def test_task_draft_intent_requires_edit_permission_and_discard_is_ephemeral(self):
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeShowContextHelp", 1)[0]
        self.assertIn("has('crear tarea','nueva tarea'", handler)
        self.assertIn("smeAssistantCan('tareas','edit')", handler)
        self.assertIn("discardAssistantTaskDraft", handler)
        self.assertIn("smeAssistantTaskDraft=null", handler)


    def test_task_draft_is_bound_to_session_and_expires(self):
        invalidation = SOURCE.split("function smeAssistantInvalidatePendingActions", 1)[1].split("function smeAssistantCancelActionProposal", 1)[0]
        self.assertIn("smeAssistantTaskDraft=null", invalidation)
        helper = SOURCE.split("function smeAssistantPrepareTaskDraft", 1)[1].split("function smeAssistantInvokeTool", 1)[0]
        self.assertIn("authentication_required", helper)
        self.assertIn("sessionToken:smeAssistantSessionToken", helper)
        self.assertIn("userId:String(smeCurrentUser.id)", helper)
        self.assertIn("expiresAt:Date.now()+10*60*1000", helper)
        task_handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("if(has('presupuesto'", 1)[0]
        self.assertIn("crear", task_handler)


    def test_active_budget_draft_answers_completeness_before_generic_follow_up(self):
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeShowContextHelp", 1)[0]
        self.assertIn("smeAssistantSummarizeBudgetDraft()", handler)
        self.assertIn("estado del borrador", handler)
        self.assertLess(handler.index("smeAssistantSummarizeBudgetDraft()"), handler.index("smeAssistantResolveFollowUp(raw)"))
        summary = SOURCE.split("function smeAssistantSummarizeBudgetDraft()", 1)[1].split("function smeAssistantUpdateBudgetDraft(raw)", 1)[0]
        for field in ("trabajoOrientativo", "vehiculoReferencia", "estimacionMinima", "clienteId", "_clientReference"):
            self.assertIn(field, summary)
        self.assertIn("no se asignó ningún precio automáticamente", summary)
        self.assertIn("Todavía no se guardó ningún presupuesto.", SOURCE)

    def test_assistant_message_input_is_slightly_shorter_without_changing_panel_geometry(self):
        self.assertIn('#smeAssistantPanel .sme-assistant-compose input{padding:8px 10px;min-height:42px;line-height:1.25;font-size:14px}', SOURCE)
        self.assertIn('height:min(76vh,680px)', SOURCE)
        self.assertIn('width:calc(100vw - 16px)', SOURCE)

    def test_send_control_is_a_centered_subtle_gold_icon_without_button_plate(self):
        compose = SOURCE.split('<form class="sme-assistant-compose"', 1)[1].split('</form>', 1)[0]
        self.assertIn('class="sme-assistant-send"', compose)
        self.assertIn('<svg viewBox="0 0 24 24"', compose)
        self.assertIn('.sme-assistant-compose button.sme-assistant-send{', SOURCE)
        self.assertIn('place-items:center', SOURCE)
        self.assertIn('background:transparent!important;border:0!important', SOURCE)
        self.assertIn('color:#dfbd82', SOURCE)

    def test_alert_badge_survives_assistant_minimization_and_is_accessible(self):
        self.assertIn('id="smeAssistantRestoreBadge"', SOURCE)
        refresh = SOURCE.split('function smeAssistantRefreshIndicator()', 1)[1].split('let smeAssistantRecognition', 1)[0]
        self.assertIn("launcher.hidden=!authenticated||minimized;", refresh)
        self.assertIn('[badge,restoreBadge].forEach(node=>', refresh)
        self.assertIn("restore.setAttribute('aria-label','Mostrar '+label)", refresh)
        self.assertIn('smeAssistantRefreshIndicator();', SOURCE.split('function smeAssistantSetMinimized(minimized)',1)[1].split('function smeAssistantRefreshIndicator()',1)[0])

    def test_assistant_remains_available_across_the_authenticated_app(self):
        refresh = SOURCE.split('function smeAssistantRefreshIndicator()', 1)[1].split('let smeAssistantRecognition', 1)[0]
        self.assertIn('const authenticated=!!(smeAuthenticated&&smeCurrentUser);', refresh)
        self.assertIn('launcher.hidden=!authenticated||minimized;', refresh)
        self.assertIn('restore.hidden=!authenticated||!minimized;', refresh)
        self.assertNotIn('contextualPages', refresh)
        self.assertNotIn('contextAllowed', refresh)

    def test_initial_alert_summary_uses_correct_singular_and_clean_punctuation(self):
        formatter = SOURCE.split("function smeAssistantFormatAlertSummary", 1)[1].split("function smeAssistantStatus", 1)[0]
        self.assertIn("list.length===1?' asunto':' asuntos'", formatter)
        self.assertIn("replace(/[.!?…]+$/,'')", formatter)
        self.assertIn("items.join(' · ')+'. Los vemos por partes.'", formatter)
        self.assertIn("smeAssistantFormatAlertSummary(state.alerts)", SOURCE)
        self.assertNotIn("asunto(s)", SOURCE)

    def test_greeting_after_initial_introduction_does_not_repeat_full_presentation(self):
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeAssistantIsMinimized", 1)[0]
        self.assertIn("const greetedBefore=smeAssistantMessages.some", handler)
        self.assertIn("greetedBefore?'¡Hola de nuevo! ¿Qué necesitás resolver?'", handler)
        self.assertIn("message.text.includes('Soy el Asistente SME.')", handler)

    def test_simple_greetings_are_handled_locally_without_model_fallback(self):
        classifier = SOURCE.split("function smeAssistantClassifyIntent", 1)[1].split("function smeAssistantReply", 1)[0]
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeAssistantIsMinimized", 1)[0]
        self.assertIn("intent:'greeting'", classifier)
        self.assertIn("requiresModel:false", classifier)
        self.assertIn("¡Hola! ¿Qué necesitás resolver en el taller?", handler)
        self.assertIn("if(/^(hola|buen dia|buenas|buenas tardes|buenas noches|que tal|como estas|como va)$/.test(query))", handler)
        self.assertIn("No tengo información suficiente para responder eso con seguridad.", handler)
        self.assertNotIn("no hay un modelo generativo conectado", handler)


    def test_assistant_own_observations_are_user_scoped_and_local(self):
        self.assertIn("const SME_ASSISTANT_OBSERVATIONS_KEY='sme_assistant_observations_v1:'", SOURCE)
        self.assertIn("function smeAssistantObservationKey()", SOURCE)
        self.assertIn("return uid?SME_ASSISTANT_OBSERVATIONS_KEY+uid:''", SOURCE)
        self.assertIn("function smeAssistantReadObservations()", SOURCE)
        self.assertIn("function smeAssistantWriteObservations(items)", SOURCE)
        self.assertIn("items.slice(-100)", SOURCE)

    def test_assistant_review_flags_only_objective_work_order_link_errors(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        self.assertIn("smeAssistantCan('trabajos','view')", review)
        self.assertIn("work_vehicle_missing", review)
        self.assertIn("work_client_missing", review)
        self.assertIn("work_owner_mismatch", review)
        self.assertNotIn("diagnostico", review)
        self.assertNotIn("estado==='Finalizado'", review)


    def test_assistant_observations_are_not_resolved_when_module_permission_is_unavailable(self):
        sync = SOURCE.split("function smeAssistantSyncObservations()", 1)[1].split("function smeAssistantSetObservationStatus", 1)[0]
        self.assertIn("const permitted={trabajos:smeAssistantCan('trabajos','view')", sync)
        self.assertIn("if(!permitted[item.category])return item", sync)
        self.assertIn("if(active.has(item.key))", sync)

    def test_assistant_observations_resolve_when_the_issue_disappears(self):
        sync = SOURCE.split("function smeAssistantSyncObservations()", 1)[1].split("function smeAssistantSetObservationStatus", 1)[0]
        self.assertIn("status:'resolved'", sync)
        self.assertIn("resolvedAt:now", sync)
        self.assertIn("item.status==='reviewed'||item.status==='dismissed'", sync)
        self.assertIn("item.status==='snoozed'", sync)
        self.assertIn("active.delete(item.key)", sync)

    def test_assistant_observation_actions_never_modify_business_records(self):
        status = SOURCE.split("function smeAssistantSetObservationStatus", 1)[1].split("function smeAssistantRenderObservations", 1)[0]
        self.assertIn("['reviewed','snoozed'].includes(status)", status)
        self.assertIn("smeAssistantIsPrimaryAdmin()", status)
        self.assertIn("smeAssistantCanReviewObservation(item)", status)
        self.assertIn("smeAssistantWriteObservations(items)", status)
        self.assertNotIn("db.", status)
        self.assertNotIn("save()", status)

    def test_assistant_welcome_restores_inline_alert_and_quick_suggestions_without_observation_link(self):
        opener = SOURCE.split("function smeAssistantOpen()", 1)[1].split("function smeAssistantPrepareBudgetDraft", 1)[0]
        self.assertIn("smeAssistantFormatAlertSummary(state.alerts)", opener)
        self.assertIn("smeAssistantSuggestions()", opener)
        self.assertNotIn("smeAssistantRenderObservations()", opener)
        summary = SOURCE.split("function smeAssistantFormatAlertSummary", 1)[1].split("const SME_ASSISTANT_OBSERVATIONS_KEY", 1)[0]
        self.assertIn("🚨 Hay ", summary)
        self.assertIn("Los vemos por partes.", summary)
        renderer = SOURCE.split("function smeAssistantRenderObservations()", 1)[1].split("function smeAssistantStatus()", 1)[0]
        self.assertNotIn("Abrir registro", renderer)
        self.assertNotIn("createElement('a')", renderer)
        self.assertNotIn("Marcar visto", renderer)
        self.assertNotIn("Ignorar 24 horas", renderer)


    def test_observation_actions_are_permission_filtered_and_admin_snooze_is_temporary(self):
        sync = SOURCE.split("function smeAssistantSyncObservations()", 1)[1].split("function smeAssistantIsPrimaryAdmin", 1)[0]
        status = SOURCE.split("function smeAssistantSetObservationStatus", 1)[1].split("function smeAssistantOpenObservation", 1)[0]
        renderer = SOURCE.split("function smeAssistantRenderObservations()", 1)[1].split("function smeAssistantStatus()", 1)[0]
        self.assertIn("return next.filter(item=>smeAssistantCanReviewObservation(item)", sync)
        self.assertIn("!smeAssistantIsPrimaryAdmin()", status)
        self.assertIn("snoozedUntil", status)
        self.assertIn("[3600000,86400000,604800000]", status)
        self.assertNotIn("Ignorar 1 hora", renderer)
        self.assertNotIn("Ignorar 7 días", renderer)
        self.assertNotIn("createElement('button')", renderer)

    def test_open_observation_rechecks_permissions_and_navigates_to_its_module(self):
        opener = SOURCE.split("function smeAssistantOpenObservation", 1)[1].split("function smeAssistantRenderObservations", 1)[0]
        self.assertIn("smeAssistantCanReviewObservation(item)", opener)
        self.assertIn("smeNavigateTo(target)", opener)
        self.assertIn("search.dispatchEvent(new Event('input'", opener)
        self.assertIn("search.value=String(item.recordId)", opener)


    def test_assistant_never_analyzes_related_entities_without_their_view_permission(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        self.assertIn("const canClients=smeAssistantCan('clientes','view'),canVehicles=smeAssistantCan('vehiculos','view'),canWorks=smeAssistantCan('trabajos','view')", review)
        self.assertIn("canVehicles&&vehicleId&&!vehicle", review)
        self.assertIn("canClients&&clientId&&!findClient(clientId)", review)
        self.assertIn("canWorks&&workId&&!work", review)
        self.assertIn("canWorks&&canClients", review)
        self.assertIn("canWorks&&canVehicles", review)

    def test_hidden_observations_are_preserved_when_related_permissions_are_removed(self):
        helper = SOURCE.split("function smeAssistantCanReviewObservation", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        sync = SOURCE.split("function smeAssistantSyncObservations()", 1)[1].split("function smeAssistantIsPrimaryAdmin", 1)[0]
        self.assertIn("return needs.every(module=>smeAssistantCan(module,'view'))", helper)
        self.assertIn("if(!smeAssistantCanReviewObservation(item))return item", sync)
        self.assertIn("return next.filter(item=>smeAssistantCanReviewObservation(item)", sync)

    def test_implicit_followups_stay_within_the_active_module(self):
        resolver = SOURCE.split("function smeAssistantResolveFollowUp", 1)[1].split("function smeAssistantNavigate", 1)[0]
        self.assertIn("'Órdenes de trabajo':'work'", resolver)
        self.assertIn("'Presupuestos':'budget'", resolver)
        self.assertIn("'Clientes':'client'", resolver)
        self.assertIn("'Vehículos':'vehicle'", resolver)
        self.assertIn("if(!pageFocus||!candidates.length)return {ambiguous:true", resolver)

    def test_implicit_followups_do_not_mix_work_orders_and_budgets(self):
        resolver = SOURCE.split("function smeAssistantResolveFollowUp", 1)[1].split("function smeAssistantNavigate", 1)[0]
        self.assertIn("La referencia implícita queda limitada al módulo activo", resolver)
        self.assertNotIn("if(context.work)candidates.push", resolver)
        self.assertNotIn("if(context.budget)candidates.push", resolver)


    def test_assistant_review_expands_to_formal_budgets_receptions_and_parts(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        for permission in ("presupuestos", "recepciones", "pedidosRepuestos"):
            self.assertIn("smeAssistantCan('" + permission + "','view')", review)
        for rule in (
            "budget_client_missing", "budget_vehicle_missing", "budget_work_missing",
            "budget_work_client_mismatch", "budget_work_vehicle_mismatch",
            "reception_client_missing", "reception_vehicle_missing", "reception_work_missing",
            "reception_owner_mismatch", "parts_client_missing", "parts_vehicle_missing",
            "parts_work_missing", "parts_work_client_mismatch", "parts_work_vehicle_mismatch"
        ):
            self.assertIn(rule, review)
        self.assertIn("q.tipo!=='Orientativo'", review)
        self.assertIn("p.tipo!=='taller'", review)

    def test_assistant_observation_review_does_not_flag_unlinked_orientative_and_workshop_restock_records(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        self.assertIn("filter(q=>q&&q.tipo!=='Orientativo')", review)
        self.assertIn("filter(p=>p&&p.tipo!=='taller')", review)
        self.assertIn("if(canClients&&clientId&&!findClient(clientId))", review)
        self.assertIn("if(canVehicles&&vehicleId&&!vehicle)", review)

    def test_waiting_for_parts_without_active_request_creates_a_direct_ot_action(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        self.assertIn("smeAssistantCan('pedidosRepuestos','view')", review)
        self.assertIn("work_waiting_parts_without_request", review)
        self.assertIn("add('trabajos',id", review)
        self.assertIn("smeAssistantNormalize(work.estado)==='esperando repuesto'", review)
        self.assertIn("p.tipo!=='taller'", review)
        status = SOURCE.split("function smeAssistantStatus()", 1)[1].split("function smeAssistantOpen()", 1)[0]
        self.assertIn("smeAssistantNormalize(work.estado)==='esperando repuesto'", status)
        self.assertIn("alerts.push('OT '", status)
        opener = SOURCE.split("function smeAssistantOpenObservation", 1)[1].split("function smeAssistantRenderObservations", 1)[0]
        self.assertIn("smeNavigateTo(target)", opener)
        self.assertIn("search.value=String(item.recordId)", opener)


    def test_waiting_parts_observation_explains_cause_and_safe_resolution(self):
        opener = SOURCE.split("function smeAssistantOpenObservation", 1)[1].split("function smeAssistantRenderObservations", 1)[0]
        self.assertIn("smeAssistantActiveObservationKey=item.key", opener)
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeAssistantPrepareBudgetDraft", 1)[0]
        self.assertIn("work_waiting_parts_without_request", handler)
        helper = SOURCE.split("function smeAssistantExplainObservation", 1)[1].split("function smeAssistantOpenObservation", 1)[0]
        self.assertIn("work_waiting_parts_without_request", helper)
        self.assertIn("Esto no demuestra que no se hayan pedido por otro medio", helper)
        self.assertIn("Cómo revisarlo:", helper)
        self.assertIn("No modifiqué ningún registro", helper)
        self.assertIn("smeAssistantCanReviewObservation(item)", handler)


    def test_all_observation_rules_have_explanations_and_safe_next_steps(self):
        helper = SOURCE.split("function smeAssistantExplainObservation", 1)[1].split("function smeAssistantOpenObservation", 1)[0]
        rules = (
            "work_vehicle_missing", "work_client_missing", "work_owner_mismatch",
            "work_waiting_parts_without_request", "budget_client_missing",
            "budget_vehicle_missing", "budget_work_missing", "budget_work_client_mismatch",
            "budget_work_vehicle_mismatch", "budget_owner_mismatch",
            "reception_client_missing", "reception_vehicle_missing", "reception_work_missing",
            "reception_owner_mismatch", "reception_work_client_mismatch",
            "reception_work_vehicle_mismatch", "parts_client_missing", "parts_vehicle_missing",
            "parts_work_missing", "parts_work_client_mismatch", "parts_work_vehicle_mismatch"
        )
        for rule in rules:
            self.assertIn(rule, helper)
        self.assertIn("smeAssistantCanReviewObservation(item)", helper)
        self.assertIn("Qué pasó:", helper)
        self.assertIn("Cómo revisarlo:", helper)
        self.assertIn("No modifiqué ningún registro", helper)

    def test_observations_are_single_plain_messages_without_cards_or_action_buttons(self):
        renderer = SOURCE.split("function smeAssistantRenderObservations()", 1)[1].split("function smeAssistantStatus()", 1)[0]
        self.assertIn("Abrir registro", renderer)
        self.assertIn("createElement('a')", renderer)
        for forbidden in ("sme-assistant-observation", "Marcar visto", "Ignorar 1 hora", "Ignorar 24 horas", "Ignorar 7 días", "createElement('button')"):
            self.assertNotIn(forbidden, renderer)
        status = SOURCE.split("function smeAssistantStatus()", 1)[1].split("function smeAssistantTaskVisible", 1)[0]
        self.assertNotIn("espera repuestos y no tiene un pedido vinculado detectable", status)
        self.assertNotIn("alerts.push(item.title)", status)
        opener = SOURCE.split("function smeAssistantOpen()", 1)[1].split("function smeAssistantPrepareBudgetDraft", 1)[0]
        self.assertNotIn("smeAssistantSuggestions()", opener)
        self.assertIn("data-assistant-observation-open", SOURCE)



if __name__ == "__main__":
    unittest.main(verbosity=2)
