"""Bot rasmlarini yig'adi: avatar.html (1024x1024) va tanishtiruv.html (640x360)."""
from pathlib import Path
here = Path(__file__).parent
defs = (here / "defs.part").read_text()
scene = (here / "scene.part").read_text()
BG = '<rect width="{w}" height="{h}" fill="url(#bg)"/><rect width="{w}" height="{h}" fill="url(#glow)"/>'
HEAD = '<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>'

avatar = (HEAD.format(css="html,body{margin:0;background:#0B3A8C}svg{display:block}") +
          f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
          f'{defs}{BG.format(w=1024, h=1024)}'
          f'<g transform="translate(51,87) scale(0.95)">{scene}</g></svg></body></html>')  # doira markaziga
(here / "avatar.html").write_text(avatar)

css = """
html,body{margin:0;width:640px;height:360px;overflow:hidden;font-family:Inter,sans-serif}
.wrap{position:relative;width:640px;height:360px}
.bg{position:absolute;inset:0}
.art{position:absolute;left:-6px;top:38px;width:330px;height:330px}
.txt{position:absolute;left:318px;top:44px;width:300px;color:#fff}
.pill{display:inline-block;background:#FFC107;color:#0B2A66;font-weight:800;font-size:12px;
      letter-spacing:1.6px;padding:6px 12px;border-radius:999px}
h1{margin:14px 0 0;font-family:'Inter Display',Inter,sans-serif;font-weight:800;font-size:42px;line-height:1.02;letter-spacing:-1px}
.sub{margin-top:12px;font-size:15px;font-weight:600;line-height:1.45;color:rgba(255,255,255,.88)}
.langs{margin-top:16px;display:flex;flex-wrap:wrap;gap:6px}
.langs span{font-size:11.5px;font-weight:700;padding:5px 8px;border-radius:8px;background:rgba(255,255,255,.14);
            border:1px solid rgba(255,255,255,.25)}
.cta{position:absolute;right:22px;bottom:20px;background:#fff;color:#0B3A8C;font-weight:800;font-size:15px;
     padding:9px 16px;border-radius:12px;box-shadow:0 6px 18px rgba(4,25,63,.35)}
"""
banner = (HEAD.format(css=css) + '<div class="wrap">'
          '<svg class="bg" viewBox="0 0 640 360" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
          f'{defs}{BG.format(w=640, h=360)}</svg>'
          f'<svg class="art" viewBox="40 150 900 900" xmlns="http://www.w3.org/2000/svg">{defs}{scene}</svg>'
          '<div class="txt"><span class="pill">ЭЛЕКТРОННАЯ ОЧЕРЕДЬ</span>'
          '<h1>Очередь<br>на границе</h1>'
          '<div class="sub">для грузовиков<br>Хоргос · Дулата · Алашанькоу</div>'
          '<div class="langs"><span>Въезд / Выезд</span><span>Запись заранее</span><span>Оплата ₸</span></div></div>'
          '<div class="cta">▶ /start</div></div></body></html>')
(here / "tanishtiruv.html").write_text(banner)
print("ok")
