// NSPanel Garage – standalone firmware
// Shows evcc data on the Sonoff NSPanel EU (own Nextion TFT) and switches the
// charge mode with the two buttons below the display. Talks directly to the evcc
// REST API; settings, firmware and TFT upload via a local web page.
//
// Operation (issue #2, variant B): left button = next charge mode, right button = next
// charge limit step, both cycle and are sent to evcc at once (swapped with "Tasten tauschen").
// With a display timeout set, the backlight goes off; the first press then only wakes it up.
#include <WiFi.h>
#include <time.h>
#include "app.h"

// after a button press the new mode stays on screen for this long, whatever evcc reports:
// evcc takes a moment to switch, and polls right after the change still return the old mode
constexpr uint32_t MODE_HOLD_MS = 5000;
constexpr uint32_t WIFI_CONNECT_MS = 20000;
constexpr uint32_t SETUP_RETRY_MS = 10UL * 60 * 1000;  // retry saved WiFi after 10 min in setup

static UiState ui;
static bool displayOn = false;
static uint32_t lastActivity = 0, setupSince = 0, optimisticAt = 0;
static int optimisticMode = -1;
static LimitKind optimisticKind = LIMIT_NONE;
static float optimisticLimit = NAN;
static uint32_t optimisticLimitAt = 0;
static uint32_t lastVersion = 0;
static uint8_t appliedBrightness = 0;
static bool dirty = true;
static bool wasUploading = false;
String lastInput = "none yet";

static void wake() {
  displayOn = true;
  backlightSet(cfg.brightness);
  appliedBrightness = cfg.brightness;
  dirty = true;
}

static void sleepDisplay() {
  displayOn = false;
  backlightSet(0);
}

// next enabled mode, Aus -> Smart -> Sofort -> Aus ...
static int nextMode(int from) {
  for (int i = 1; i <= MODE_COUNT; i++) {
    int m = (from + i) % MODE_COUNT;
    if (cfg.modeEnabled[m]) return m;
  }
  return from;
}

// next charge limit step after cur in the configured list, wrapping around. A value that is
// not in the list (e.g. the vehicle's own limit) goes to the next higher step; 0 kWh = no limit.
static float nextLimit(const String &list, float cur) {
  float steps[16];
  int n = 0, from = 0;
  while (n < 16 && from <= (int) list.length()) {
    int comma = list.indexOf(',', from);
    if (comma < 0) comma = list.length();
    String t = list.substring(from, comma);
    t.trim();
    if (!t.isEmpty()) steps[n++] = t.toFloat();
    from = comma + 1;
  }
  if (n == 0) return NAN;
  if (isnan(cur)) return steps[0];
  for (int i = 0; i < n; i++)
    if (fabsf(steps[i] - cur) < 0.5f) return steps[(i + 1) % n];
  auto rank = [](float v) { return v <= 0 ? 1e9f : v; };   // "no limit" counts as highest
  for (int i = 0; i < n; i++)
    if (rank(steps[i]) > rank(cur)) return steps[i];
  return steps[0];
}

static bool connectWifi() {
  if (cfg.wifiSsid.isEmpty()) return false;
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(cfg.hostname.c_str());
  WiFi.setAutoReconnect(true);
  WiFi.begin(cfg.wifiSsid.c_str(), cfg.wifiPass.c_str());
  uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_CONNECT_MS) delay(100);
  return WiFi.status() == WL_CONNECTED;
}

static void startSetupAp() {
  uint8_t mac[6];
  WiFi.macAddress(mac);
  char ssid[32];
  snprintf(ssid, sizeof ssid, "%s-%02X%02X", AP_PREFIX, mac[4], mac[5]);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(ssid, nullptr, 6);          // open network, fixed channel 6
  ui.setupMode = true;
  ui.setupSsid = ssid;
  ui.ip = WiFi.softAPIP().toString();
  setupSince = millis();
}

void setup() {
  Serial.begin(115200);
  Serial.printf("\nNSPanel Garage %s, reset reason %d\n", FW_VERSION, (int) esp_reset_reason());
  configLoad();
  buttonsBegin();
  displayBegin();

  bool online = connectWifi();
  if (!online) startSetupAp();
  else {
    ui.ip = WiFi.localIP().toString();
    configTzTime("CET-1CEST,M3.5.0,M10.5.0/3", "pool.ntp.org", "time.cloudflare.com");   // local time
  }

  webBegin(ui.setupMode);
  if (!ui.setupMode) {
    evccBegin();
    updaterBegin();
  }

  lastActivity = millis();
  wake();
}

void loop() {
  webLoop();
  uint32_t now = millis();

  // ---- TFT upload running: leave the display alone, redraw when it is done
  if (tftBusy()) {
    wasUploading = true;
    delay(5);
    return;
  }
  if (wasUploading) {
    wasUploading = false;
    delay(1500);          // display restarts after the upload
    displayInvalidate();
    wake();
  }
  if (displayLoop()) {   // the display restarted (e.g. after a TFT update) and is back at full brightness
    backlightSet(displayOn ? cfg.brightness : 0);
    if (displayOn) appliedBrightness = cfg.brightness;
    dirty = true;
  }

  // ---- setup mode: only show the instructions, retry the saved WiFi now and then
  if (ui.setupMode) {
    if (!cfg.wifiSsid.isEmpty() && now - setupSince > SETUP_RETRY_MS) ESP.restart();
    displayRender(EvccState(), ui);
    delay(20);
    return;
  }

  EvccState s = evccGet();

  // ---- buttons: one step per press, sent to evcc right away
  int modePresses, limitPresses;
  buttonsTake(modePresses, limitPresses);
  LimitKind kind = limitKind(s);
  float curLimit = kind == LIMIT_SOC ? s.limitSoc : kind == LIMIT_KWH ? s.limitKwh : NAN;
  if (optimisticKind != LIMIT_NONE && optimisticKind == kind) curLimit = optimisticLimit;
  if (modePresses || limitPresses) {
    String what = modePresses ? "mode button" : "limit button";
    int cur = optimisticMode >= 0 ? optimisticMode : s.mode;
    if (!displayOn) {
      wake();
      what += ", woke display";
    } else if (modePresses) {
      if (cur < 0) {
        what += ", mode unknown";
      } else {
        int next = nextMode(cur);
        optimisticMode = next;
        optimisticAt = now;
        evccSetMode(next);
        what += ", -> " + cfg.modeApi[next];
      }
    } else if (kind == LIMIT_NONE) {
      what += ", no vehicle connected";
    } else {
      float next = nextLimit(kind == LIMIT_SOC ? cfg.limitSocSteps : cfg.limitKwhSteps, curLimit);
      if (!isnan(next)) {
        optimisticKind = kind;
        optimisticLimit = curLimit = next;
        optimisticLimitAt = now;
        evccSetLimit(kind, next);
        what += ", -> " + (kind == LIMIT_KWH && next == 0 ? String("voll") : wholeNum(next) + (kind == LIMIT_SOC ? " %" : " kWh"));
      }
    }
    lastInput = String(now / 1000) + " s: " + what;
    Serial.printf("[%lu] input: %s\n", now, lastInput.c_str());
    lastActivity = now;
    dirty = true;
  }

  // ---- optimistic mode: held for MODE_HOLD_MS after the last press, then evcc decides again
  if (optimisticMode >= 0 && now - optimisticAt > MODE_HOLD_MS) {
    optimisticMode = -1;
    dirty = true;
  }
  if (updaterBusy() != ui.updating) {
    ui.updating = updaterBusy();
    if (ui.updating) wake();
    dirty = true;
  }

  if (optimisticKind != LIMIT_NONE && now - optimisticLimitAt > MODE_HOLD_MS) {
    optimisticKind = LIMIT_NONE;
    dirty = true;
  }
  if (kind != ui.limitKind || !(curLimit == ui.limit || (isnan(curLimit) && isnan(ui.limit)))) {
    ui.limitKind = kind;
    ui.limit = curLimit;
    dirty = true;
  }

  int shown = optimisticMode >= 0 ? optimisticMode : s.mode;
  if (shown != ui.mode) {
    ui.mode = shown;
    dirty = true;
  }

  // ---- backlight
  if (displayOn && cfg.timeoutS > 0 && now - lastActivity > (uint32_t) cfg.timeoutS * 1000) sleepDisplay();
  if (!displayOn && cfg.timeoutS == 0) wake();
  if (displayOn && appliedBrightness != cfg.brightness) {
    backlightSet(cfg.brightness);
    appliedBrightness = cfg.brightness;
  }

  // ---- new data
  uint32_t v = evccVersion();
  if (v != lastVersion) {
    lastVersion = v;
    dirty = true;
  }

  // the display keeps its content while the backlight is off, so draw anyway;
  // displayRender only sends what changed
  if (dirty) {
    displayRender(s, ui);
    dirty = false;
  }
  if (displayDecoTick()) dirty = true;
  delay(5);
}
