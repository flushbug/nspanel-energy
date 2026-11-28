// NSPanel Garage – standalone firmware
// Shows evcc data on the Sonoff NSPanel EU (own Nextion TFT) and switches the
// charge mode with the two buttons below the display. Talks directly to the evcc
// REST API; settings, firmware and TFT upload via a local web page.
//
// Operation: left button = one mode down, right = one mode up, sent to evcc at once
// (no confirmation, same as the ESPHome variant). With a display timeout set, the
// backlight goes off; the first press then only wakes it up.
#include <WiFi.h>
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

// next enabled mode in direction dir, no wrap-around (like the ESPHome variant)
static int stepMode(int from, int dir) {
  for (int m = from + dir; m >= 0 && m < MODE_COUNT; m += dir)
    if (cfg.modeEnabled[m]) return m;
  return from;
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
  else ui.ip = WiFi.localIP().toString();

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
  if (displayLoop()) dirty = true;

  // ---- setup mode: only show the instructions, retry the saved WiFi now and then
  if (ui.setupMode) {
    if (!cfg.wifiSsid.isEmpty() && now - setupSince > SETUP_RETRY_MS) ESP.restart();
    displayRender(EvccState(), ui);
    delay(20);
    return;
  }

  EvccState s = evccGet();

  // ---- buttons: one step per press, sent to evcc right away
  int steps = buttonsTakeSteps();
  if (steps != 0) {
    int cur = optimisticMode >= 0 ? optimisticMode : s.mode;
    String what = steps > 0 ? "right" : "left";
    if (!displayOn) {
      wake();
      what += ", woke display";
    } else if (cur < 0) {
      what += ", mode unknown";
    } else {
      int next = stepMode(cur, steps > 0 ? 1 : -1);
      if (next != cur) {
        optimisticMode = next;
        optimisticAt = now;
        evccSetMode(next);
        what += ", -> " + cfg.modeApi[next];
      } else {
        what += ", already at the end";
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
  delay(5);
}
