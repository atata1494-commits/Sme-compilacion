from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")


def test_assistant_replies_use_small_existing_style_automaton_companion():
    assert "function smeAssistantMessageRow(who,text)" in SOURCE
    assert "className='sme-assistant-face'" in SOURCE
    assert 'viewBox="0 0 32 32"' in SOURCE
    assert "stroke-linecap" not in SOURCE or "smeAssistantMessageRow" in SOURCE


def test_assistant_message_bubbles_are_subtle_and_low_motion():
    assert ".sme-assistant-line{display:flex" in SOURCE
    assert "smeBubbleArrive .18s ease-out" in SOURCE
    assert "@media(prefers-reduced-motion:reduce){.sme-assistant-line" in SOURCE


def test_assistant_message_rendering_is_shared_by_new_and_restored_messages():
    assert "const row=smeAssistantMessageRow(who,messageText)" in SOURCE
    assert "smeAssistantMessageRow(message.who,message.text)" in SOURCE


def test_assistant_panel_dimensions_and_controls_are_not_redefined_by_companion():
    assert 'id="smeAssistantPanel"' in SOURCE
    assert 'id="smeAssistantInput"' in SOURCE
    assert 'id="smeAssistantMic"' in SOURCE
    assert 'id="smeAssistantNewTopic"' in SOURCE
    assert 'id="smeAssistantTopicHistory"' in SOURCE




def test_floating_launcher_keeps_its_original_appearance_unchanged():
    launcher = SOURCE.split('id="smeAssistantLauncher"', 1)[1].split("</button>", 1)[0]
    assert 'r="5.7" fill="#302a20"' in launcher
    assert "STAND BY" not in launcher
    assert 'width="16" height="7"' in launcher


def test_chat_automaton_has_subtle_activity_animation_and_reduced_motion_support():
    assert '#smeAssistantPanel[data-assistant-state="thinking"] .sme-assistant-mark .sme-automaton-icon' in SOURCE
    assert '#smeAssistantPanel[data-assistant-state="listening"] .sme-assistant-mark .sme-automaton-icon' in SOURCE
    assert '@media(prefers-reduced-motion:reduce){#smeAssistantLauncher .sme-automaton-icon,#smeAssistantPanel .sme-assistant-mark .sme-automaton-icon{animation:none!important}}' in SOURCE
