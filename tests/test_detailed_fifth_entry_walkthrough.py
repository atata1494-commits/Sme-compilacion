from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "index.html").read_text(encoding="utf-8")


def test_detailed_walkthrough_has_independent_per_user_state():
    assert "sme_detailed_tour_v1_" in SOURCE
    assert "function smeDetailedTourKey()" in SOURCE
    assert "function smeReadDetailedTourState()" in SOURCE
    assert "function smeWriteDetailedTourState(state)" in SOURCE
    assert "sme_welcome_state_v3_" in SOURCE


def test_detailed_walkthrough_is_offered_from_fifth_login_only_once():
    assert "state.loginCount=(Number(state.loginCount)||0)+1" in SOURCE
    assert "if(state.loginCount<5||state.prompted)return" in SOURCE
    assert "latest.prompted=true" in SOURCE
    assert "smeOfferFifthEntryTour();const state=smeReadWelcomeState()" in SOURCE


def test_detailed_walkthrough_can_be_skipped_and_replayed_from_help():
    assert "Ahora no, quizás más adelante" in SOURCE
    assert 'id="smeReplayDetailedTour"' in SOURCE
    assert "Ver recorrido completo de SME" in SOURCE
    assert "smeStartDetailedTour()" in SOURCE


def test_detailed_walkthrough_covers_core_modules_and_assistant():
    for topic in (
        "Clientes y vehículos",
        "Recepción y órdenes de trabajo",
        "Presupuestos y gestión",
        "Equipo, tareas y respaldos",
        "El asistente de SME",
    ):
        assert topic in SOURCE


def test_existing_welcome_flow_remains_separate():
    assert "function smeWelcomeKey(){return 'sme_welcome_state_v3_'" in SOURCE
    assert "function smeShowWelcomeReminder()" in SOURCE
    assert "function smeShowWelcomeTourStep" in SOURCE
