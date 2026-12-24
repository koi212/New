from flask import Flask, request, jsonify
from flask_cors import CORS
import pyautogui, pygetwindow as gw, subprocess, os, io, base64, time

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3
app = Flask(__name__)
CORS(app)

def focus_window(title_part, wait=5):
    end = time.time() + wait
    while time.time() < end:
        wins = [w for w in gw.getAllWindows() if title_part.lower() in w.title.lower() and w.title.strip()]
        if wins:
            w = wins[0]
            try:
                if w.isMinimized: w.restore()
                w.activate(); time.sleep(0.5); w.maximize()
            except Exception: pass
            time.sleep(0.5)
            pyautogui.click(w.left + w.width // 2, w.top + w.height // 2)
            time.sleep(0.3)
            return w.title
        time.sleep(0.5)
    return None

@app.route('/health')
def health():
    w, h = pyautogui.size()
    return jsonify(ok=True, screen={"width": w, "height": h})

@app.route('/screenshot')
def screenshot():
    img = pyautogui.screenshot()
    buf = io.BytesIO(); img.save(buf, format='PNG')
    return jsonify(ok=True, image="data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), width=img.width, height=img.height)

@app.route('/click', methods=['POST'])
def click():
    d = request.json or {}
    x, y = int(d['x']), int(d['y'])
    pyautogui.moveTo(x, y, duration=0.4)
    pyautogui.click(x, y, clicks=int(d.get('clicks', 1)), button=d.get('button', 'left'))
    return jsonify(ok=True, x=x, y=y)

@app.route('/drag', methods=['POST'])
def drag():
    d = request.json or {}
    x1, y1, x2, y2 = int(d['x1']), int(d['y1']), int(d['x2']), int(d['y2'])
    pyautogui.moveTo(x1, y1, duration=0.4)
    pyautogui.dragTo(x2, y2, duration=0.8, button='left')
    return jsonify(ok=True)

@app.route('/type', methods=['POST'])
def type_text():
    d = request.json or {}
    if d.get('focus'): focus_window(str(d['focus']))
    pyautogui.write(str(d.get('text', '')), interval=0.02)
    if d.get('enter'): pyautogui.press('enter')
    return jsonify(ok=True)

@app.route('/hotkey', methods=['POST'])
def hotkey():
    d = request.json or {}
    if d.get('keys'): pyautogui.hotkey(*d['keys'])
    return jsonify(ok=True)

@app.route('/open', methods=['POST'])
def open_app():
    d = request.json or {}
    target = str(d.get('app', '')).strip()
    known = {
        'notepad': ('notepad.exe', 'Notepad'),
        'calculator': ('calc.exe', 'Calculator'),
        'paint': ('mspaint.exe', 'Paint'),
        'chrome': ('chrome.exe', 'Chrome'),
        'edge': ('msedge.exe', 'Edge'),
        'fruity loops': (r'C:\Program Files\Image-Line\【entity-FL Studio¦canonical_name=FL Studio】 2024\FL64.exe', '【entity-FL Studio¦canonical_name=FL Studio】'),
        '【entity-fl studio¦canonical_name=FL Studio】': (r'C:\Program Files\Image-Line\【entity-FL Studio¦canonical_name=FL Studio】 2024\FL64.exe', '【entity-FL Studio¦canonical_name=FL Studio】'),
    }
    cmd, title = known.get(target.lower(), (target, target))
    try:
        subprocess.Popen([cmd]) if os.path.exists(cmd) else subprocess.Popen(cmd, shell=True)
        return jsonify(ok=True, opened=cmd, focused=focus_window(title, wait=8))
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 500

@app.route('/search_files', methods=['POST'])
def search_files():
    q = str((request.json or {}).get('query', '')).lower()
    found = []
    for name in ['Desktop','Downloads','Documents','Videos','Music','Pictures']:
        root = os.path.expanduser('~\\' + name)
        if not os.path.isdir(root): continue
        for dirpath, _, files in os.walk(root):
            for f in files:
                if q in f.lower():
                    found.append(os.path.join(dirpath, f))
                    if len(found) >= 50: return jsonify(ok=True, results=found)
    return jsonify(ok=True, results=found)

if __name__ == '__main__':
    print('DeskPilot bridge running on http://127.0.0.1:8765')
    app.run(host='127.0.0.1', port=8765)