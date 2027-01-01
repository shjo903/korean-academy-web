# -*- coding: utf-8 -*-
"""국어끝판왕 전체 테스트: python3 work/korean-academy-web/tests/run_all.py

브라우저 검증(test_ui_mobile.py)은 이 작업 환경의 Chromium 공용 라이브러리가 필요하다.
run_all.py가 자동으로 LD_LIBRARY_PATH를 붙여 실행한다.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SUITES = ["test_static.py", "test_content.py", "test_bisang.py", "test_engine.py", "test_games.py", "test_game_rules.py", "test_pad_hub.py", "test_video.py", "test_ui_mobile.py", "test_ui_allunits.py", "test_zigzag.py", "test_review.py", "test_review_ooo_20261226.py", "test_review_ui.py", "test_category.py", "test_trial_print.py", "test_blankpeek.py", "test_director_trial.py", "test_seven.py", "test_game3d.py", "test_mock.py", "test_mock_phase1_20261225.py", "test_mock_legacy_20261229.py", "test_unit_card_20261224.py", "test_mic_mode_20261224.py", "test_game_unit_source_20261224.py", "test_reading_20261225.py", "test_ko_mic_fuzzy_20261226.py", "test_game_mic_20261226.py", "test_cloze_mic_20261226.py", "test_kor_5card_20270101.py"]
LIB = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"


def main():
    env = dict(os.environ)
    if os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
        env["LD_LIBRARY_PATH"] = LIB + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
        env["TMPDIR"] = APP
    failed, passed = [], []
    for s in SUITES:
        print("\n" + "=" * 70)
        print("● " + s)
        print("=" * 70)
        r = subprocess.run([sys.executable, os.path.join(HERE, s)], cwd=HERE, env=env)
        (passed if r.returncode == 0 else failed).append(s)
    print("\n" + "=" * 70)
    if failed:
        print("실패: " + ", ".join(failed))
        return 1
    print("모든 테스트 통과 (%d개 묶음)" % len(SUITES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
