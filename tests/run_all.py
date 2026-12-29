"""Release gate: runs every Cuey test and fails (exit 1) if any check fails or a suite crashes.
Test media: tests/fixtures. Outputs (screenshots, suite_result.json) go to the current folder.
    python3 tests/run_all.py"""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SUITES = ['feature_suite.py', 'browser_suite.py', 'share_e2e.py', 'save_media_e2e.py', 'desktop_google_e2e.py', 'site_outcomes.py', 'fade_e2e.py', 'freeze_e2e.py', 'replay_e2e.py', 'canva_e2e.py', 'update_e2e.py', 'evs_e2e.py', 'remote_e2e.py', 'pptx_fit_e2e.py', 'ui_dialogs_e2e.py', 'ctx_menu_e2e.py', 'web_restart_e2e.py', 'logo_e2e.py', 'music_e2e.py', 'music_mode_e2e.py', 'slide_music_loop_e2e.py', 'quick_toggles_e2e.py', 'create_cue_e2e.py', 'field_e2e.py', 'open_file_e2e.py', 'take_e2e.py', 'widget_e2e.py', 'widget2_e2e.py', 'hidden_out_e2e.py', 'sound_here_e2e.py', 'engine_rows_e2e.py', 'layout_narrow_e2e.py', 'black_stays_e2e.py', 'slideshow_live_e2e.py', 'beta_switch_e2e.py', 'scene_e2e.py']
bad = []
for s in SUITES:
    for attempt in (1, 2):  # a suite that CRASHED before reporting (test-harness bug, e.g. Playwright's WebSocket stand-in) gets one more run; a FAIL never does
        p = subprocess.run([sys.executable, os.path.join(HERE, s)], capture_output=True, text=True, timeout=1800)
        out = p.stdout + p.stderr
        m = re.findall(r'^(\d+)/(\d+) passed$', out, re.M)
        if m or attempt == 2: break
        print(f'     {s}: crashed before reporting — running it once more')
    fails = [l for l in out.splitlines() if l.startswith('FAIL ')]
    ok = bool(m) and m[-1][0] == m[-1][1] and not fails
    print(f"{'OK  ' if ok else 'RED '} {s}: {m[-1][0] + '/' + m[-1][1] if m else 'no result'}")
    for l in fails[:20]: print('     ' + l[:300])
    if not ok:
        bad.append(s)
        if not m: print(out[-2000:])
print('\nRELEASE GATE:', 'GREEN' if not bad else 'RED — ' + ', '.join(bad))
sys.exit(1 if bad else 0)
