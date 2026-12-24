import json, time, base64, requests, ctypes
from google import genai
from google.genai import types

BRIDGE = "http://127.0.0.1:8765"
MODEL = "gemini-3.5-flash-lite"

key = ""
for line in open(".env", encoding="utf-8"):
    if line.startswith("GEMINI_API_KEY"):
        key = line.split("=", 1)[1].strip().strip('"').strip("'")
client = genai.Client(api_key=key)

def minimize_self():
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd: ctypes.windll.user32.ShowWindow(hwnd, 6)
    time.sleep(0.5)

def restore_self():
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        ctypes.windll.user32.ShowWindow(hwnd, 9)
        ctypes.windll.user32.SetForegroundWindow(hwnd)

def screenshot():
    r = requests.get(BRIDGE + "/screenshot", timeout=10).json()
    return base64.b64decode(r["image"].split(",", 1)[1]), r["width"], r["height"]

def ask_brain(img, prompt):
    for attempt in range(1, 6):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=[types.Part.from_bytes(data=img, mime_type="image/png"), prompt],
            )
            return resp.text
        except Exception as e:
            print(f"Brain busy/error (try {attempt}/5): {str(e)[:120]}", flush=True)
            time.sleep(5 * attempt)
    return None

def do(action, w, h):
    a = action.get("action")
    if a == "open":
        print("  OPEN:", action.get("app"))
        requests.post(BRIDGE + "/open", json={"app": action.get("app", "")}, timeout=30)
    elif a == "click":
        x, y = int(action["x"] / 1000 * w), int(action["y"] / 1000 * h)
        print(f"  CLICK: {x},{y}  ({action.get('why','')})")
        requests.post(BRIDGE + "/click", json={"x": x, "y": y, "clicks": action.get("clicks", 1)}, timeout=10)
    elif a == "drag":
        x1, y1 = int(action["x1"] / 1000 * w), int(action["y1"] / 1000 * h)
        x2, y2 = int(action["x2"] / 1000 * w), int(action["y2"] / 1000 * h)
        print(f"  DRAG: {x1},{y1} -> {x2},{y2}  ({action.get('why','')})")
        requests.post(BRIDGE + "/drag", json={"x1": x1, "y1": y1, "x2": x2, "y2": y2}, timeout=10)
    elif a == "type":
        print("  TYPE:", action.get("text", "")[:80])
        requests.post(BRIDGE + "/type", json={"text": action.get("text", ""), "enter": action.get("enter", False)}, timeout=30)
    elif a == "hotkey":
        print("  HOTKEY:", action.get("keys"))
        requests.post(BRIDGE + "/hotkey", json={"keys": action.get("keys", [])}, timeout=10)
    elif a == "wait":
        print("  WAIT:", action.get("seconds", 2))
        time.sleep(float(action.get("seconds", 2)))
    time.sleep(1)

def run_task(goal):
    history = []
    minimize_self()
    try:
        for step in range(1, 31):
            img, w, h = screenshot()
            # loop warning if last 3 actions are nearly the same
            loop_warn = ""
            if len(history) >= 3:
                last = [str(x)[:60] for x in history[-3:]]
                if len(set(last)) == 1:
                    loop_warn = "WARNING: You repeated the same action 3 times and it is NOT working. You MUST do something completely different now, e.g. a hotkey, open the app again, or click a different place."
            prompt = f"""You control a Windows desktop ({w}x{h}) to finish this goal: {goal}
{loop_warn}
Look at the screenshot. Reply with ONLY one JSON object, no other text.
Coordinates are 0-1000 relative to the screenshot (0,0 top-left, 1000,1000 bottom-right).

Choose ONE next action:
{{"action":"open","app":"paint"}}  app can be: notepad, calculator, paint, chrome, edge, fruity loops, or a full .exe path
{{"action":"click","x":500,"y":500,"clicks":1,"why":"what you are clicking"}}
{{"action":"drag","x1":200,"y1":300,"x2":400,"y2":500,"why":"what you are drawing or dragging"}}
{{"action":"type","text":"text to type","enter":false}}
{{"action":"hotkey","keys":["ctrl","t"]}}
{{"action":"wait","seconds":3}}
{{"action":"done","why":"goal finished"}}

Rules:
- IGNORE PowerShell, terminal, DeskPilot, Meta AI chat, and any code blocks or copy buttons on screen. Never click them.
- NEVER click browser tabs or the Windows taskbar. They do not help.
- BROWSER SEARCH RECIPE: open chrome, then hotkey ctrl+t for new tab, then hotkey ctrl+l for address bar, then type the search words with enter true, then wait 3, then read the results on screen. Do not click tabs to search.
- Only reply done if you can SEE the finished result inside the target app itself.
- If the target app is not open, FIRST action must be open it.
- NEVER type the goal itself. Only type text the goal asks to write inside the target app.
- One small step only. After opening an app, click inside it before typing, except Chrome where you use ctrl+t then ctrl+l.
- Drawing in Paint: use pencil tool and straight drag lines, not shape tools, unless goal says shapes.
- Calculator: type like 148*24 and enter.
- If an action did not change the screen, do not repeat it.
Steps already done: {history}"""
            text = ask_brain(img, prompt)
            if text is None:
                print("Brain still busy after retries, stopping task.")
                break
            text = text.strip().replace("```json", "").replace("```", "").strip()
            try:
                action = json.loads(text[text.find("{"):text.rfind("}") + 1])
            except Exception:
                print("Brain gave bad reply:", text[:200])
                continue
            print(f"Step {step}: {action}", flush=True)
            if action.get("action") == "done":
                print("DONE:", action.get("why", ""))
                break
            do(action, w, h)
            history.append(action)
        else:
            print("Stopped after 30 steps.")
    finally:
        restore_self()

print("DeskPilot Agent ready. Emergency stop: slam mouse to TOP-LEFT corner.")
while True:
    goal = input("\nTell DeskPilot what to do (or 'exit'): ").strip()
    if goal.lower() in ("exit", "quit"):
        break
    if goal:
        run_task(goal)