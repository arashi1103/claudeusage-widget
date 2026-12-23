import webview
import re
import sys
import threading
import time
import os
import json
import socket

# Single-instance guard: binding a fixed localhost port fails if a copy is
# already running, preventing duplicate overlapping windows.
_SINGLE_INSTANCE_PORT = 47564
_single_instance_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    _single_instance_socket.bind(('127.0.0.1', _SINGLE_INSTANCE_PORT))
except OSError:
    sys.exit(0)

if sys.platform == 'darwin':
    APPDATA = os.path.expanduser("~/Library/Application Support/ClaudeUsageWidget")
elif sys.platform == 'win32':
    APPDATA = os.path.join(os.environ["LOCALAPPDATA"], "ClaudeUsageWidget")
else:
    APPDATA = os.path.expanduser("~/.local/share/ClaudeUsageWidget")
os.makedirs(APPDATA, exist_ok=True)
STATE_FILE = os.path.join(APPDATA, "state.json")

USAGE_URL = "https://claude.ai/settings/usage"
REFRESH_SECONDS = 600  # 10 minutes

LOG_FILE = os.path.join(APPDATA, "widget.log")


def log(msg):
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 100_000:
            os.replace(LOG_FILE, LOG_FILE + ".old")
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}\n")
    except Exception:
        pass


mascot_window = None
scraper_window = None
login_visible = False

MASCOT_HTML = """<!doctype html>
<html><head><style>
  html,body{margin:0;padding:0;width:100%;height:100%;background:#e7f2f1;overflow:hidden;font-family:'Segoe UI',sans-serif;user-select:none;}
  #outer{width:100%;height:100%;box-sizing:border-box;position:relative;display:flex;align-items:center;justify-content:center;}
  #card{
    width:162px;height:152px;flex-shrink:0;box-sizing:border-box;position:relative;
    background:linear-gradient(160deg,#eafcfb,#c8f1ec);
    border:2px solid #7fd8d0;border-radius:16px;
    padding:6px 8px 8px;display:flex;flex-direction:column;align-items:center;
    transition:background .8s ease,border-color .8s ease;
    transform-origin:center center;
    --text:#0a9d95;--text-soft:#4a938c;--bar1:#5fd8cd;--bar2:#0ABAB5;
  }
  .icons{position:absolute;top:4px;right:6px;display:flex;gap:5px;z-index:5;}
  .icons span{font-size:10px;color:#4fa89f;cursor:pointer;}
  .icons span:hover{color:#1d7a70;}
  #mascot{width:46px;height:46px;margin-top:9px;}
  .pcts{display:flex;gap:12px;margin-top:2px;}
  .pct-block{display:flex;flex-direction:column;align-items:center;}
  .pct-num{font-size:19px;font-weight:700;color:var(--text);line-height:1;transition:color .8s ease;}
  .pct-tag{font-size:8px;color:var(--text-soft);letter-spacing:.5px;margin-top:1px;transition:color .8s ease;}
  .bar-wrap{width:42px;height:5px;background:#c3ece7;border-radius:3px;overflow:hidden;margin-top:3px;}
  .bar{height:100%;background:linear-gradient(90deg,var(--bar1),var(--bar2));border-radius:3px;transition:width .6s ease,background .8s ease;}
  .reset-line{font-size:7px;color:var(--text-soft);margin-top:4px;text-align:center;line-height:1.15;width:46px;transition:color .8s ease;}
  #status{font-size:8px;color:#e08a4f;margin-top:2px;text-align:center;}
  #grip{position:absolute;right:1px;bottom:1px;width:14px;height:14px;cursor:nwse-resize;z-index:10;
    background:linear-gradient(135deg, transparent 0%, transparent 45%, #7fd8d0 45%, #7fd8d0 55%, transparent 55%, transparent 65%, #7fd8d0 65%, #7fd8d0 75%, transparent 75%);}
</style></head>
<body>
<div id="outer">
<div id="card" class="pywebview-drag-region">
  <div class="icons pywebview-drag-region">
    <span title="Log in / show browser" onclick="pywebview.api.toggle_login()">&#128100;</span>
    <span title="Refresh now" onclick="pywebview.api.refresh_now()">&#8635;</span>
    <span title="Close" onclick="pywebview.api.close_widget()">&#10005;</span>
  </div>
  <svg id="mascot" class="pywebview-drag-region" viewBox="0 0 100 100"></svg>
  <div class="pcts">
    <div class="pct-block">
      <div class="pct-num" id="session-num">--%</div>
      <div class="pct-tag">SESSION</div>
      <div class="bar-wrap"><div class="bar" id="bar-session" style="width:0%"></div></div>
      <div class="reset-line" id="reset-session">--</div>
    </div>
    <div class="pct-block">
      <div class="pct-num" id="week-num">--%</div>
      <div class="pct-tag">WEEK</div>
      <div class="bar-wrap"><div class="bar" id="bar-week" style="width:0%"></div></div>
      <div class="reset-line" id="reset-week">--</div>
    </div>
  </div>
  <div id="status"></div>
</div>
<div id="grip"></div>
</div>
<script>
const PALETTE = [
  {hair:'#4f8fd8', blush:'#bfe0ff', bg1:'#eaf4fd', bg2:'#cfe6fa', border:'#a9cdf0', outer:'#e4eef8', text:'#26588f', textSoft:'#3f74b8', bar1:'#6fa8e6', bar2:'#2a5ea3'},
  {hair:'#e8637a', blush:'#ffd0da', bg1:'#fdeef1', bg2:'#fbd6dd', border:'#f0a9b8', outer:'#f8e4e8', text:'#a02f47', textSoft:'#c24a63', bar1:'#f0879a', bar2:'#b83950'},
  {hair:'#4fbf7a', blush:'#c9f2d8', bg1:'#eefaf1', bg2:'#d3f0dd', border:'#a9dfbb', outer:'#e6f5ea', text:'#227249', textSoft:'#3fa267', bar1:'#7ed6a0', bar2:'#2e8a54'},
  {hair:'#e0a83f', blush:'#ffe9bf', bg1:'#fdf6e8', bg2:'#fbeac7', border:'#eecf8f', outer:'#f8f0e0', text:'#8f6512', textSoft:'#b58726', bar1:'#f0c674', bar2:'#a67a1a'},
  {hair:'#9f6fd8', blush:'#e3d2ff', bg1:'#f4eefd', bg2:'#e3d2fa', border:'#c9aeee', outer:'#eee7f8', text:'#5c3494', textSoft:'#7a4fb8', bar1:'#c19eec', bar2:'#6f3fb0'}
];
let lastHourIndex = -1;

function buildMascot(idx){
  const c = PALETTE[idx];
  document.getElementById('mascot').innerHTML = `
    <path d="M22 60 Q19 49 30 48 Q33 38 46 40 Q50 33 54 40 Q67 38 70 48 Q81 49 78 60
             L78 84 Q78 96 64 96 L36 96 Q22 96 22 84 Z"
          fill="#fdf6ea" stroke="#ddd0b6" stroke-width="2"/>
    <ellipse cx="50" cy="60" rx="13" ry="6" fill="${c.hair}"/>
    <circle cx="13" cy="76" r="9" fill="#fdf6ea" stroke="#ddd0b6" stroke-width="2"/>
    <circle cx="87" cy="76" r="9" fill="#fdf6ea" stroke="#ddd0b6" stroke-width="2"/>
    <circle cx="37" cy="94" r="8" fill="${c.hair}"/>
    <circle cx="63" cy="94" r="8" fill="${c.hair}"/>
    <circle cx="50" cy="37" r="22" fill="#fdf6ea" stroke="#ddd0b6" stroke-width="2"/>
    <path d="M29 31 C 27 15, 41 6, 56 8 C 72 11, 83 18, 85 23 C 87 26, 83 30, 77 27
             C 66 22, 54 18, 42 24 C 37 27, 32 30, 29 31 Z"
          fill="${c.hair}"/>
    <circle cx="84" cy="24" r="6" fill="#fdf6ea" stroke="#ddd0b6" stroke-width="2"/>
    <path d="M35 33 Q50 26 65 33" fill="none" stroke="${c.hair}" stroke-width="3" stroke-linecap="round"/>
    <circle id="eyeL" cx="42" cy="40" r="3.3" fill="#4a3f28"/>
    <circle id="eyeR" cx="58" cy="40" r="3.3" fill="#4a3f28"/>
    <path id="mouth" d="M44 48 Q50 52 56 48" stroke="#a98f66" stroke-width="2" fill="none" stroke-linecap="round"/>
    <ellipse cx="33" cy="45" rx="4" ry="2.5" fill="${c.blush}" opacity="0.85"/>
    <ellipse cx="67" cy="45" rx="4" ry="2.5" fill="${c.blush}" opacity="0.85"/>
  `;
}

function applyPalette(idx){
  const c = PALETTE[idx];
  const card = document.getElementById('card');
  card.style.background = `linear-gradient(160deg, ${c.bg1}, ${c.bg2})`;
  card.style.borderColor = c.border;
  card.style.setProperty('--text', c.text);
  card.style.setProperty('--text-soft', c.textSoft);
  card.style.setProperty('--bar1', c.bar1);
  card.style.setProperty('--bar2', c.bar2);
  document.body.style.background = c.outer;
}

function applyHourlyMascot(){
  const idx = new Date().getHours() % PALETTE.length;
  if(idx !== lastHourIndex){
    lastHourIndex = idx;
    buildMascot(idx);
    applyPalette(idx);
    setMood(lastPct);
  }
}
setInterval(applyHourlyMascot, 30000);

let lastPct = 0;
function setMood(pct){
  const mouth = document.getElementById('mouth');
  const eyeL = document.getElementById('eyeL');
  const eyeR = document.getElementById('eyeR');
  if(isNaN(pct)){ return; }
  lastPct = pct;
  if(pct < 50){
    mouth.setAttribute('d','M44 48 Q50 52 56 48');
    eyeL.setAttribute('r','3.3'); eyeR.setAttribute('r','3.3');
  } else if(pct < 80){
    mouth.setAttribute('d','M44 49 Q50 50 56 49');
    eyeL.setAttribute('r','3'); eyeR.setAttribute('r','3');
  } else {
    mouth.setAttribute('d','M43 51 Q50 46 57 51');
    eyeL.setAttribute('r','2.5'); eyeR.setAttribute('r','2.5');
  }
}

const BASE_W = 162, BASE_H = 152;
function rescaleCard(){
  const scale = Math.min(window.innerWidth / BASE_W, window.innerHeight / BASE_H);
  document.getElementById('card').style.transform = `scale(${scale})`;
}
window.addEventListener('resize', rescaleCard);
rescaleCard();

let resizing = false, startX = 0, startY = 0, startW = 0, startH = 0;
document.getElementById('grip').addEventListener('mousedown', e => {
  resizing = true; startX = e.screenX; startY = e.screenY;
  startW = window.innerWidth; startH = window.innerHeight;
  e.preventDefault(); e.stopPropagation();
});
window.addEventListener('mousemove', e => {
  if(!resizing) return;
  let w = Math.max(140, startW + (e.screenX - startX));
  let h = w * (BASE_H / BASE_W);
  if(h < 130){ h = 130; w = h * (BASE_W / BASE_H); }
  pywebview.api.resize_widget(Math.round(w), Math.round(h));
});
window.addEventListener('mouseup', () => { resizing = false; });
function updateUsage(session, week, sessionReset, weekReset, statusText){
  document.getElementById('session-num').innerText = (session === '?' ? '?' : session + '%');
  document.getElementById('week-num').innerText = (week === '?' ? '?' : week + '%');
  document.getElementById('bar-session').style.width = (isNaN(parseFloat(session)) ? 0 : session) + '%';
  document.getElementById('bar-week').style.width = (isNaN(parseFloat(week)) ? 0 : week) + '%';
  document.getElementById('reset-session').innerText = sessionReset || '';
  document.getElementById('reset-week').innerText = weekReset || '';
  document.getElementById('status').innerText = statusText || '';
  setMood(Math.max(parseFloat(session) || 0, parseFloat(week) || 0));
}
applyHourlyMascot();
</script>
</body></html>
"""


class MascotAPI:
    def close_widget(self):
        os._exit(0)

    def refresh_now(self):
        threading.Thread(target=scrape_once, daemon=True).start()

    def resize_widget(self, w, h):
        try:
            mascot_window.resize(int(w), int(h))
        except Exception:
            pass

    def toggle_login(self):
        global login_visible
        login_visible = not login_visible
        if login_visible:
            scraper_window.show()
        else:
            scraper_window.hide()


def extract_usage(text):
    percents = re.findall(r'(\d{1,3})%\s*used', text)
    session_pct = percents[0] if len(percents) > 0 else None
    week_pct = percents[1] if len(percents) > 1 else None
    # Split at the weekly section so each "Resets ..." line is attributed to
    # the right column - at 0% there is no session reset line at all, which
    # used to shift the weekly reset into the session slot.
    split_at = text.find('All models')
    if split_at == -1:
        split_at = text.find('Weekly limits')
    if split_at == -1:
        session_part, week_part = text, ''
    else:
        session_part, week_part = text[:split_at], text[split_at:]
    session_match = re.search(r'Resets[^\n]*', session_part)
    week_match = re.search(r'Resets[^\n]*', week_part)
    session_reset = session_match.group(0) if session_match else ''
    week_reset = week_match.group(0) if week_match else ''
    return session_pct, week_pct, session_reset, week_reset


def push_update(session_pct, week_pct, session_reset, week_reset, status_text=''):
    if mascot_window is None:
        return
    safe_session_reset = (session_reset or '').replace("'", "").replace('"', '')
    safe_week_reset = (week_reset or '').replace("'", "").replace('"', '')
    safe_status = (status_text or '').replace("'", "").replace('"', '')
    s = session_pct if session_pct is not None else '?'
    w = week_pct if week_pct is not None else '?'
    mascot_window.evaluate_js(
        f"updateUsage('{s}', '{w}', '{safe_session_reset}', '{safe_week_reset}', '{safe_status}')"
    )
    if session_pct is not None and week_pct is not None:
        with open(STATE_FILE, 'w') as f:
            json.dump({
                'session': session_pct, 'week': week_pct,
                'session_reset': session_reset, 'week_reset': week_reset
            }, f)


def wait_for_usage_text(timeout, poll=2):
    waited = 0
    while waited < timeout:
        time.sleep(poll)
        waited += poll
        try:
            text = scraper_window.evaluate_js('document.body.innerText') or ''
        except Exception:
            text = ''
        if re.search(r'\d{1,3}%\s*used', text):
            return text
    return None


def ensure_scraper_not_minimized():
    """Windows suspends a minimized WebView2 window (page loads but can't be
    read). Something outside our control occasionally minimizes the hidden
    scraper window, so un-minimize it before every scrape attempt."""
    if sys.platform != 'win32' or login_visible:
        return
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        pid = os.getpid()
        found = []

        # FindWindow-by-title proved unreliable here (returned 0 for windows
        # that exist), so walk this process's own top-level windows instead.
        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def visit(hwnd, _lparam):
            owner = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                buf = ctypes.create_unicode_buffer(64)
                user32.GetWindowTextW(hwnd, buf, 64)
                if buf.value == 'Claude Login':
                    found.append(hwnd)
            return True

        user32.EnumWindows(visit, 0)
        for hwnd in found:
            if user32.IsIconic(hwnd):
                log(f"scraper window was minimized (hwnd={hwnd}); restoring")
                user32.ShowWindow(hwnd, 9)   # SW_RESTORE
                user32.ShowWindow(hwnd, 0)   # SW_HIDE
    except Exception as e:
        log(f"ensure_scraper_not_minimized failed: {e!r}")


def page_is_broken():
    """True when the scraper page is blank or a browser error page (e.g. the
    network was still down right after the PC woke from sleep) - as opposed
    to a real login page the user might be mid-way through."""
    try:
        text = (scraper_window.evaluate_js('document.body.innerText') or '').strip().lower()
    except Exception:
        return True
    if len(text) < 30:
        return True
    return any(m in text for m in ("can't reach", "can’t reach", 'err_', 'no internet', 'took too long'))


def scrape_once():
    global login_visible
    try:
        text = None
        for attempt in range(3):
            ensure_scraper_not_minimized()
            scraper_window.load_url(USAGE_URL)
            text = wait_for_usage_text(timeout=8)
            if text is not None or not page_is_broken():
                break
            time.sleep(10)  # offline / still waking up - retry quietly before nagging
        if text is None and page_is_broken():
            try:
                snippet = (scraper_window.evaluate_js('document.body.innerText') or '')[:120].replace('\n', ' ')
            except Exception as e:
                snippet = f'evaluate_js failed: {e!r}'
            log(f"no connection, retrying (page text: {snippet!r})")
            push_update(None, None, '', '', 'No connection, retrying')
            return False
        if text is None:
            # Not logged in (or session expired) - show the window so the
            # user can log in, then keep watching. Never reload a real login
            # page (it would blow away the step they're mid-way through), but
            # do reload if the page dies underneath us (e.g. connection drop).
            push_update(None, None, '', '', 'Please log in in the window that opened')
            scraper_window.show()
            login_visible = True
            deadline = time.time() + 1800
            while text is None and time.time() < deadline:
                text = wait_for_usage_text(timeout=30, poll=3)
                if text is None and page_is_broken():
                    scraper_window.load_url(USAGE_URL)
            if text is not None:
                scraper_window.hide()
                login_visible = False
        if text is not None:
            session_pct, week_pct, session_reset, week_reset = extract_usage(text)
            push_update(session_pct, week_pct, session_reset, week_reset, '')
            return True
        else:
            push_update(None, None, '', '', 'Still not logged in, click the person icon')
            return False
    except Exception as e:
        log(f"scrape_once crashed: {e!r}")
        push_update(None, None, '', '', 'Refresh failed, retrying')
        return False


def scrape_loop():
    while True:
        success = scrape_once()
        time.sleep(REFRESH_SECONDS if success else 15)


def on_mascot_loaded():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE) as f:
                d = json.load(f)
            push_update(d['session'], d['week'], d.get('session_reset', ''), d.get('week_reset', ''), 'loading...')
        except Exception:
            pass
    threading.Thread(target=scrape_loop, daemon=True).start()


if __name__ == '__main__':
    api = MascotAPI()
    mascot_window = webview.create_window(
        'Claude Usage', html=MASCOT_HTML, width=162, height=152,
        x=40, y=40, frameless=True, on_top=True, resizable=True,
        min_size=(140, 130),
        easy_drag=False, js_api=api, background_color='#DFF6F4'
    )
    scraper_window = webview.create_window(
        'Claude Login', USAGE_URL, hidden=True, on_top=True,
        width=1000, height=800, x=260, y=120
    )
    mascot_window.events.loaded += on_mascot_loaded

    def guard_scraper_close():
        # Clicking X on the login window would destroy it and permanently
        # kill the scraper (leaving the widget stuck on "Please log in" with
        # nothing to log in to), so hide it instead. This must ONLY apply to
        # a user click: refusing to close during Windows shutdown/logoff made
        # pythonw.exe veto the shutdown, which left the widget alive but
        # blank (WebView2 already killed) after the user cancelled it.
        if sys.platform != 'win32' or getattr(guard_scraper_close, 'done', False):
            return
        guard_scraper_close.done = True
        try:
            from System.Windows.Forms import CloseReason, FormWindowState
        except Exception:
            return
        for _ in range(100):
            form = getattr(scraper_window, 'native', None)
            if form is not None:
                break
            time.sleep(0.1)
        else:
            return

        def on_form_closing(sender, args):
            global login_visible
            if args.CloseReason == CloseReason.UserClosing:
                args.Cancel = True
                login_visible = False
                scraper_window.hide()
        form.FormClosing += on_form_closing

        def on_form_resize(sender, args):
            # A minimized WebView2 window is suspended by Windows: the page
            # stays loaded but can't be read, so every scrape looked like
            # "no connection" for hours. Minimizing = hide instead.
            global login_visible
            if form.WindowState == FormWindowState.Minimized:
                form.WindowState = FormWindowState.Normal
                login_visible = False
                scraper_window.hide()
        form.Resize += on_form_resize
    scraper_window.events.loaded += lambda: threading.Thread(target=guard_scraper_close, daemon=True).start()

    icon_name = 'icon.ico' if sys.platform == 'win32' else 'icon.png'
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), icon_name)
    webview.start(
        storage_path=os.path.join(APPDATA, 'webview_data'), private_mode=False,
        icon=icon_path if os.path.exists(icon_path) else None
    )
