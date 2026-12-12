"""Pruebas de regresión para el módulo de Presupuestos independiente de SME."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHELL = (ROOT / "index.html").read_text(encoding="utf-8")
MODULE = (ROOT / "src" / "budget" / "budget-module.js").read_text(encoding="utf-8")
STYLE = (ROOT / "src" / "budget" / "budget-module.css").read_text(encoding="utf-8")


class BudgetQualityTests(unittest.TestCase):
    def test_presupuestos_is_mounted_as_a_separate_module(self):
        self.assertIn("import { renderBudgetModule } from './src/budget/budget-module.js';", SHELL)
        self.assertIn("else if(page==='presupuestos') renderBudgetModule(", SHELL)
        self.assertIn("export function renderBudgetModule(ctx)", MODULE)
        self.assertIn("import './budget-module.css';", MODULE)

    def test_previous_monolithic_budget_implementation_is_removed(self):
        for legacy in ("function smeOrientativeAmount(", "function smeOrientativePdfBase64(", "function smeInitQuickLaborEstimate(", "function smeInitBudgetLaborTimeAssist(", "function smeBudgetDocumentHtml(", "function smeSetOrientativeBudgetExpanded("):
            self.assertNotIn(legacy, SHELL)
        self.assertIn("sme-budget-v2", MODULE)
        self.assertIn("sme-budget-v2", STYLE)

    def test_formal_quote_has_separate_concepts_and_calculated_total(self):
        self.assertIn('name="laborAmount"', MODULE)
        self.assertIn('name="partsAmount"', MODULE)
        self.assertIn('name="otherAmount"', MODULE)
        self.assertIn("const totalValue=()=>parseMoney(labor.value)+parseMoney(parts.value)+parseMoney(other.value);", MODULE)
        self.assertIn("importe:String(laborValue+partsValue+otherValue)", MODULE)
        self.assertIn("Los importes no pueden ser negativos.", MODULE)

    def test_money_inputs_use_argentine_thousands_separators(self):
        self.assertIn("replace(/\\B(?=(\\d{3})+(?!\\d))/g, '.')", MODULE)
        self.assertIn("new Intl.NumberFormat('es-AR'", MODULE)
        self.assertIn("input.addEventListener('blur',()=>{if(input.value)input.value=moneyInput(input.value)});", MODULE)

    def test_quick_quote_defaults_to_one_price_and_range_is_opt_in(self):
        self.assertIn('name="quickPrice"', MODULE)
        self.assertIn('name="usePriceRange"', MODULE)
        self.assertIn('name="quickPriceMax"', MODULE)
        self.assertIn("if(requestedRange&&(high<low||high<=0))", MODULE)
        self.assertIn("usarRangoPrecio:!!requestedRange", MODULE)

    def test_installment_options_are_calculated_and_conditions_are_visible(self):
        self.assertIn("Opciones de cuotas para el cliente", MODULE)
        self.assertIn('name="installmentCount"', MODULE)
        self.assertIn("count+' cuotas estimadas de '+amount(total/count)", MODULE)
        self.assertIn("Confirmá que el medio de pago realmente ofrece esta condición.", MODULE)

    def test_time_assistant_searches_progressively_inside_budget(self):
        self.assertIn("Asistente de tiempos orientativos", MODULE)
        self.assertIn("initializeLaborAssist('quick')", MODULE)
        self.assertIn("initializeLaborAssist('formal')", MODULE)
        self.assertIn("data-budget-time-select", MODULE)
        self.assertNotIn("data-budget-open-times", MODULE)
        self.assertIn("if(!words.length)", MODULE)
        self.assertIn("words.every(word=>searchable(item).includes(word))", MODULE)
        self.assertIn(".slice(0,5)", MODULE)
        self.assertIn("ver hasta 5 coincidencias", MODULE)
        self.assertIn("if(selected){results.innerHTML='';return}", MODULE)
        self.assertIn("form.elements.hoursEstimatedUsual.value=String(usual)", MODULE)
        self.assertIn("form.elements.laborAmount.value=moneyInput(usual*rate)", MODULE)

    def test_saved_quote_is_restored_if_storage_save_fails(self):
        self.assertIn("const old=[...db.presupuestos];", MODULE)
        self.assertIn("db.presupuestos.splice(0,db.presupuestos.length,...old);", MODULE)
        self.assertIn("Los datos del formulario siguen disponibles", MODULE)

    def test_customer_pdf_keeps_original_design_and_omits_internal_footer(self):
        start = MODULE.index("const customerDocument = q =>")
        end = MODULE.index("const filteredQuotes =", start)
        document = MODULE[start:end]
        for field in ("hourlyCost", "partsCost", "targetMarginPct", "paymentFeePct", "analisisInterno"):
            self.assertNotIn(field, document)
        self.assertNotIn("Los costos, márgenes y cálculos internos del taller", document)
        self.assertIn("Precio estimado", document)
        self.assertIn("Consulta orientativa", document)
        self.assertIn("if(q.ofrecerCuotasQuick && Number(q.cantidadCuotasQuick)>1)", document)
        self.assertIn("amount(parseMoney(q.estimacionMinima)/Number(q.cantidadCuotasQuick))", document)
        self.assertNotIn("amount(total/Number(q.cantidadCuotasQuick))", document)
        self.assertIn("Condición del medio de pago", document)
        self.assertIn("Presupuesto de reparación", document)
        self.assertIn("No se realizarán trabajos adicionales sin autorización", document)
        self.assertIn("border-bottom:3px solid #b99861", document)
        self.assertIn('content:"SERVICIOS MECÁNICOS ENZO"', document)
        self.assertIn("rgba(23,58,62,.075)", document)
        self.assertNotIn('content:"SME"', document)

    def test_customer_share_message_uses_only_customer_facing_fields(self):
        start = MODULE.index("const quoteText = q =>")
        end = MODULE.index("const customerDocument = q =>", start)
        share_message = MODULE[start:end]
        for field in ("analisisInterno", "hourlyCost", "partsCost", "targetMarginPct", "paymentFeePct", "updatedByUser", "lastAppliedPrice"):
            self.assertNotIn(field, share_message)
        self.assertIn("Importe: ", share_message)
        self.assertIn("Alcance: ", share_message)
        self.assertIn("Alternativa de pago: ", share_message)

    def test_printed_document_is_built_from_customer_whitelist(self):
        start = MODULE.index("const buildDocumentHtml = q =>")
        end = MODULE.index("const filteredQuotes =", start)
        printed = MODULE[start:end]
        self.assertIn("customerDocument(q)", printed)
        self.assertNotIn("analisisInterno", printed)
        self.assertNotIn("targetMarginPct", printed)
        self.assertNotIn("hourlyCost", printed)

    def test_internal_profitability_analysis_is_permission_gated(self):
        self.assertIn("const canReadCosts = can('presupuestos', 'costs');", MODULE)
        self.assertIn("const canEditCosts = can('presupuestos', 'costs-edit');", MODULE)
        self.assertIn("SOLO USO INTERNO", MODULE)
        self.assertIn("if(!canEditCosts)return;", MODULE)
        self.assertIn("const denominator=1-(v.targetMarginPct+v.paymentFeePct+v.taxRatePct)/100", MODULE)

    def test_only_draft_budgets_can_receive_suggested_price_and_price_is_never_reduced(self):
        self.assertIn("String(r.q.estado||'Borrador')!=='Borrador'", MODULE)
        self.assertIn("Math.ceil(Math.max(previousPrice,r.suggested,lineTotal))", MODULE)
        self.assertIn("lastAppliedPrice", MODULE)

    def test_module_keeps_customer_vehicle_work_relationships(self):
        self.assertIn("clienteId:String(values.get('clienteId')||'')", MODULE)
        self.assertIn("vehiculoId:String(values.get('vehiculoId')||'')", MODULE)
        self.assertIn("trabajoId:String(values.get('trabajoId')||'')", MODULE)
        self.assertIn('data-budget-related="trabajos"', MODULE)

    def test_editing_quick_quote_preserves_original_date(self):
        self.assertIn("tipo:'Orientativo',fecha:editingQuote?.fecha||dateToday()", MODULE)

    def test_budget_edit_tracks_timestamp_without_overwriting_original_date(self):
        self.assertIn("fecha:editingQuote?.fecha||values.get('fecha')||dateToday()", MODULE)
        self.assertIn("creadoEn:editingQuote?.creadoEn||editedAt", MODULE)
        self.assertIn("editadoEn:editingQuote?editedAt", MODULE)
        self.assertIn("editadoPor:editingQuote?String(ctx.currentUser?.id||ctx.currentUser?.username||'')", MODULE)

    def test_budget_edits_keep_a_field_change_audit_trail(self):
        self.assertIn("quote.historialEdiciones=[...(previous.historialEdiciones||[])", MODULE)
        self.assertIn("campos:changedFields", MODULE)
        self.assertIn("usuario:quote.editadoPor||''", MODULE)

    def test_budget_history_displays_each_edit_and_escapes_user_data(self):
        self.assertIn("const editHistory=Array.isArray(q.historialEdiciones)?q.historialEdiciones:[];", MODULE)
        self.assertIn("Ver historial de cambios ('+editHistory.length+')", MODULE)
        self.assertIn("parsedDate.toLocaleString('es-AR')", MODULE)
        self.assertIn("fields.map(field=>esc(field)).join(', ')", MODULE)
        self.assertIn("entry?.usuario?' · '+esc(entry.usuario)", MODULE)

    def test_internal_cost_analysis_changes_are_added_to_budget_audit_history(self):
        self.assertIn("function appendQuoteAudit(quote, previous, fields)", MODULE)
        self.assertIn("appendQuoteAudit(q,previousQuote,['analisisInterno'])", MODULE)
        self.assertIn("campos: [...new Set(fields)]", MODULE)
        self.assertIn("Análisis interno guardado y registrado en el historial", MODULE)

    def test_applying_suggested_price_is_audited_and_rollback_restores_history(self):
        self.assertIn("appendQuoteAudit(r.q,previousQuote,['manoObra','importe','analisisInterno'])", MODULE)
        self.assertIn("historialEdiciones:[...(r.q.historialEdiciones||[])]", MODULE)
        self.assertIn("No se confirmó el cambio de precio; se restauraron los datos anteriores.", MODULE)


    def test_internal_cost_currency_fields_use_argentine_money_parsing(self):
        self.assertIn("bindMoneyInputs(form);", MODULE[MODULE.index("function bindCostForm"):])
        self.assertIn("currencyFields=new Set(['hourlyCost','partsCost','externalCost','consumablesCost','shippingCost','overheadCost','paymentFeeFixed'])", MODULE)
        self.assertIn("currencyFields.has(name)?parseMoney(form.elements[name]?.value)", MODULE)


    def test_formal_budget_supports_itemized_labor_and_parts(self):
        self.assertIn('data-budget-lines="'+kind+'"', MODULE)
        self.assertIn("['labor','parts']", MODULE)
        self.assertIn('data-line-field="description"', MODULE)
        self.assertIn('data-line-field="quantity"', MODULE)
        self.assertIn('data-line-field="unitPrice"', MODULE)
        self.assertIn('name="laborAmount"', MODULE)
        self.assertIn('name="partsAmount"', MODULE)
        self.assertIn("manoObraItems:laborItems,repuestosItems:partsItems", MODULE)
        self.assertIn("lineItemsTotal", MODULE)

    def test_pdf_and_customer_share_include_itemized_budget_and_official_logo(self):
        self.assertIn("sme-budget-watermark", MODULE)
        self.assertIn("data:image/svg+xml;charset=utf-8", MODULE)
        self.assertIn("lineItemsText(q.manoObraItems", MODULE)
        self.assertIn("lineItemsText(q.repuestosItems", MODULE)
        self.assertIn("const lineDetails = q.tipo === 'Orientativo' ? '' :", MODULE)

    def test_selecting_work_order_copies_only_its_job_description(self):
        self.assertIn("workDescription=String(order.trabajo||order.problema||'').trim()", MODULE)
        self.assertIn("description.value=workDescription", MODULE)
        self.assertNotIn("order.repuestos", MODULE[MODULE.index("work.addEventListener('change'"):MODULE.index("const paintInstallments",MODULE.index("work.addEventListener('change'"))])

    def test_multi_row_budget_draft_rebuilds_dynamic_rows_before_input_events(self):
        start = SHELL.index("function smeRestoreFormDrafts(){")
        end = SHELL.index("function smeNavigateTo", start)
        restore = SHELL[start:end]
        self.assertLess(restore.index("sme:draft-restored"), restore.index("restored.forEach(el=>"))
        self.assertIn("JSON.parse(form.elements[group.kind+'ItemsJson']?.value||'[]')", MODULE)

    def test_form_clear_button_discards_only_unsaved_form_data(self):
        self.assertIn("Limpiar formulario", SHELL)
        self.assertIn("smeStyledConfirm('Limpiar formulario'", SHELL)
        self.assertIn("localStorage.removeItem(smeDraftKey(form))", SHELL)
        self.assertIn("Los registros ya guardados no se eliminarán", SHELL)


if __name__ == "__main__":
    unittest.main()