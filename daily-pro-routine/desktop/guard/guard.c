/* repline-guard.exe: small helper for the Repline Windows app (1.50.0).
   - Tells Repline whether the game window is in front (for the crosshair), as lines on stdout:
       "fg 1 <left> <top> <right> <bottom>"   game in front, rect of its monitor in physical pixels
       "fg 0"                                 something else in front
       "blocked win|alttab|altesc|ctrlesc"    Game Mode stopped a key
   - Game Mode ("block 1"): while the game window is in front, it stops the keys that throw you out of the game:
     Windows key (a quick double tap still works), Alt+Tab, Alt+Esc, Ctrl+Esc. Ctrl+Alt+Del always works.
   - "clip 1": keeps the mouse on the game's monitor while the game is in front.
   Commands come as lines on stdin: block 0|1, clip 0|1, target <exe name>, quit. The helper ends when stdin closes,
   so it never outlives Repline. It never reads or touches the game itself. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define WM_CMD (WM_APP + 1)

static DWORD mainTid;
static HHOOK kh = NULL;
static int blockOn = 0, clipOn = 0, fgGame = -1, clipped = 0;
static char target[96] = "fortniteclient-win64-shipping.exe";
static HWND lastHwnd = NULL;
static int lastIsGame = 0;
static DWORD lastWinTap = 0;
static int winPass = 0, winBlocked = 0;
static RECT monRect;

static void out(const char *s) { fputs(s, stdout); fputc('\n', stdout); fflush(stdout); }

static int isGameWindow(HWND h) {
  if (!h) return 0;
  if (h == lastHwnd) return lastIsGame;
  DWORD pid = 0;
  GetWindowThreadProcessId(h, &pid);
  int r = 0;
  HANDLE p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
  if (p) {
    char path[MAX_PATH];
    DWORD n = MAX_PATH;
    if (QueryFullProcessImageNameA(p, 0, path, &n)) {
      char *b = strrchr(path, '\\');
      b = b ? b + 1 : path;
      r = _stricmp(b, target) == 0;
    }
    CloseHandle(p);
  }
  lastHwnd = h;
  lastIsGame = r;
  return r;
}

static LRESULT CALLBACK kbProc(int code, WPARAM wp, LPARAM lp) {
  if (code == HC_ACTION && blockOn) {
    KBDLLHOOKSTRUCT *k = (KBDLLHOOKSTRUCT *)lp;
    if (!(k->flags & LLKHF_INJECTED) && isGameWindow(GetForegroundWindow())) {
      int down = (wp == WM_KEYDOWN || wp == WM_SYSKEYDOWN);
      DWORD vk = k->vkCode;
      if (vk == VK_LWIN || vk == VK_RWIN) {
        if (down) {
          if (winPass) return CallNextHookEx(NULL, code, wp, lp);
          if (winBlocked) return 1; /* key repeat while held */
          if (lastWinTap && k->time - lastWinTap < 400) { winPass = 1; lastWinTap = 0; return CallNextHookEx(NULL, code, wp, lp); }
          lastWinTap = k->time;
          winBlocked = 1;
          out("blocked win");
          return 1;
        }
        if (winPass) { winPass = 0; return CallNextHookEx(NULL, code, wp, lp); }
        if (winBlocked) { winBlocked = 0; return 1; }
      }
      if (down && (k->flags & LLKHF_ALTDOWN)) {
        if (vk == VK_TAB) { out("blocked alttab"); return 1; }
        if (vk == VK_ESCAPE) { out("blocked altesc"); return 1; }
      }
      if (down && vk == VK_ESCAPE && (GetAsyncKeyState(VK_CONTROL) & 0x8000) && !(GetAsyncKeyState(VK_SHIFT) & 0x8000)) { out("blocked ctrlesc"); return 1; }
    }
  }
  return CallNextHookEx(NULL, code, wp, lp);
}

static void setBlock(int on) {
  blockOn = on;
  if (on && !kh) {
    kh = SetWindowsHookExA(WH_KEYBOARD_LL, kbProc, GetModuleHandleA(NULL), 0);
    if (!kh) out("error hook");
  } else if (!on && kh) {
    UnhookWindowsHookEx(kh);
    kh = NULL;
  }
  winPass = winBlocked = 0;
}

static void unclip(void) { if (clipped) { ClipCursor(NULL); clipped = 0; } }

static void tick(void) {
  HWND f = GetForegroundWindow();
  int g = isGameWindow(f);
  if (g) {
    MONITORINFO mi;
    mi.cbSize = sizeof(mi);
    if (GetMonitorInfoA(MonitorFromWindow(f, MONITOR_DEFAULTTONEAREST), &mi)) {
      if (g != fgGame || memcmp(&mi.rcMonitor, &monRect, sizeof(RECT)) != 0) {
        monRect = mi.rcMonitor;
        char b[96];
        snprintf(b, sizeof b, "fg 1 %ld %ld %ld %ld", monRect.left, monRect.top, monRect.right, monRect.bottom);
        out(b);
      }
      if (clipOn) { ClipCursor(&monRect); clipped = 1; } else unclip();
    }
  } else {
    if (g != fgGame) out("fg 0");
    unclip();
  }
  fgGame = g;
}

static DWORD WINAPI reader(LPVOID unused) {
  (void)unused;
  char line[256];
  while (fgets(line, sizeof line, stdin)) {
    size_t n = strlen(line);
    while (n && (line[n - 1] == '\n' || line[n - 1] == '\r' || line[n - 1] == ' ')) line[--n] = 0;
    char *copy = (char *)malloc(n + 1);
    if (!copy) continue;
    memcpy(copy, line, n + 1);
    PostThreadMessageA(mainTid, WM_CMD, 0, (LPARAM)copy);
  }
  PostThreadMessageA(mainTid, WM_QUIT, 0, 0);
  return 0;
}

int main(void) {
  /* physical pixels on every monitor */
  HMODULE u = GetModuleHandleA("user32.dll");
  typedef BOOL(WINAPI * SetCtx)(HANDLE);
  SetCtx sc = u ? (SetCtx)GetProcAddress(u, "SetProcessDpiAwarenessContext") : NULL;
  if (!sc || !sc((HANDLE)-4)) SetProcessDPIAware();

  mainTid = GetCurrentThreadId();
  MSG m;
  PeekMessageA(&m, NULL, WM_USER, WM_USER, PM_NOREMOVE); /* create the message queue before the reader posts */
  CreateThread(NULL, 0, reader, NULL, 0, NULL);
  SetTimer(NULL, 0, 150, NULL);
  out("ready");
  while (GetMessageA(&m, NULL, 0, 0) > 0) {
    if (m.message == WM_CMD) {
      char *c = (char *)m.lParam;
      if (!strncmp(c, "block ", 6)) setBlock(c[6] == '1');
      else if (!strncmp(c, "clip ", 5)) { clipOn = c[5] == '1'; if (!clipOn) unclip(); }
      else if (!strncmp(c, "target ", 7) && strlen(c + 7) < sizeof target) { strcpy(target, c + 7); lastHwnd = NULL; fgGame = -1; }
      else if (!strcmp(c, "quit")) { free(c); break; }
      free(c);
      continue;
    }
    if (m.message == WM_TIMER) { tick(); continue; }
    TranslateMessage(&m);
    DispatchMessageA(&m);
  }
  setBlock(0);
  unclip();
  return 0;
}
