"""Saytdagi tugma va maydonlarni aniqlash uchun yordamchi.

    python -m bot.qoldau.record

Saqlangan sessiya bilan Playwright Inspector ochiladi. Saytda navbat olish
jarayonini qo'lda bajaring — Inspector har bir bosish/to'ldirish uchun selektorni
ko'rsatadi. Ularni qoldau_scenario.json → booking.steps ga ko'chiring.
"""
import subprocess
import sys

from ..config import config


def main() -> None:
    cmd = [sys.executable, "-m", "playwright", "codegen", "--lang", "ru-RU"]
    if config.storage_state.exists():
        cmd += ["--load-storage", str(config.storage_state)]
    cmd.append(config.qoldau_base_url + "/ru")
    subprocess.run(cmd, check=False)


if __name__ == "__main__":
    main()
