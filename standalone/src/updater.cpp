// Firmware updates from GitHub Releases.
//   check:   GET https://api.github.com/repos/<GITHUB_REPO>/releases/latest
//            -> tag_name (e.g. "v0.2.0") and the asset "nspanel-garage-<version>-ota.bin"
//   install: download the asset (GitHub redirects to its asset host) and flash it
// Runs in its own task so the TLS handshakes never block the buttons or the display.
// With auto update on, the panel checks shortly after boot and then every 12 hours
// and installs a newer release right away. TLS is verified against github_ca.h.
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <HTTPUpdate.h>
#include <ArduinoJson.h>
#include "app.h"
#include "github_ca.h"

#ifndef GITHUB_REPO
#define GITHUB_REPO "flushbug/nspanel-energy"
#endif

constexpr uint32_t FIRST_CHECK_MS = 60UL * 1000;
constexpr uint32_t CHECK_EVERY_MS = 12UL * 60 * 60 * 1000;
constexpr const char *ASSET_PREFIX = "nspanel-garage-";
constexpr const char *ASSET_SUFFIX = "-ota.bin";

static SemaphoreHandle_t lock;
static UpdateInfo info;
static volatile bool wantCheck = false, wantInstall = false, busy = false;

UpdateInfo updaterGet() {
  if (!lock) return info;
  xSemaphoreTake(lock, portMAX_DELAY);
  UpdateInfo c = info;
  xSemaphoreGive(lock);
  return c;
}

static void setStatus(const String &s) {
  Serial.printf("[%lu] update: %s\n", millis(), s.c_str());
  xSemaphoreTake(lock, portMAX_DELAY);
  info.status = s;
  xSemaphoreGive(lock);
}

void updaterCheckNow() { wantCheck = true; }
void updaterInstallNow() { wantInstall = true; }
bool updaterBusy() { return busy; }

// "v1.2.3" / "1.2.3" -> comparable number; missing parts count as 0
static uint32_t versionNum(String v) {
  v.trim();
  if (v.startsWith("v") || v.startsWith("V")) v.remove(0, 1);
  uint32_t parts[3] = {0, 0, 0};
  int idx = 0;
  for (size_t i = 0; i < v.length() && idx < 3; i++) {
    char c = v[i];
    if (c >= '0' && c <= '9') parts[idx] = parts[idx] * 10 + (c - '0');
    else if (c == '.') idx++;
    else break;  // "-beta" etc.
  }
  return parts[0] * 1000000 + parts[1] * 1000 + parts[2];
}

static void check() {
  WiFiClientSecure tls;
  tls.setCACert(GITHUB_ROOT_CAS);
  HTTPClient http;
  http.setTimeout(10000);
  http.useHTTP10(true);
  if (!http.begin(tls, "https://api.github.com/repos/" GITHUB_REPO "/releases/latest")) {
    setStatus("check failed: invalid URL");
    return;
  }
  http.setUserAgent("nspanel-garage/" FW_VERSION);
  http.addHeader("Accept", "application/vnd.github+json");
  int code = http.GET();
  if (code != 200) {
    setStatus(code == 404 ? String("no release published yet")
                          : "check failed: " + (code > 0 ? "HTTP " + String(code) : HTTPClient::errorToString(code)));
    http.end();
    return;
  }
  JsonDocument filter;
  filter["tag_name"] = true;
  filter["assets"][0]["name"] = true;
  filter["assets"][0]["browser_download_url"] = true;
  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, http.getStream(), DeserializationOption::Filter(filter));
  http.end();
  if (err) {
    setStatus(String("check failed: JSON ") + err.c_str());
    return;
  }
  String tag = doc["tag_name"] | "";
  String url;
  for (JsonObjectConst a : doc["assets"].as<JsonArrayConst>()) {
    String n = a["name"] | "";
    if (n.startsWith(ASSET_PREFIX) && n.endsWith(ASSET_SUFFIX)) url = a["browser_download_url"] | "";
  }
  bool newer = !tag.isEmpty() && versionNum(tag) > versionNum(FW_VERSION);
  xSemaphoreTake(lock, portMAX_DELAY);
  info.latest = tag;
  info.url = url;
  info.available = newer && !url.isEmpty();
  info.checkedAt = millis();
  xSemaphoreGive(lock);
  if (newer && url.isEmpty()) setStatus("release " + tag + " has no " + String(ASSET_PREFIX) + "…" + ASSET_SUFFIX);
  else setStatus(newer ? "update " + tag + " available" : "up to date (" + tag + ")");
}

static void install() {
  UpdateInfo u = updaterGet();
  if (!u.available) {
    setStatus("nothing to install");
    return;
  }
  busy = true;
  setStatus("installing " + u.latest + " …");
  WiFiClientSecure tls;
  tls.setCACert(GITHUB_ROOT_CAS);
  httpUpdate.setFollowRedirects(HTTPC_STRICT_FOLLOW_REDIRECTS);
  httpUpdate.rebootOnUpdate(true);   // restarts right after a successful flash
  t_httpUpdate_return r = httpUpdate.update(tls, u.url, "nspanel-garage/" FW_VERSION);
  busy = false;
  if (r == HTTP_UPDATE_FAILED) setStatus("install failed: " + httpUpdate.getLastErrorString());
  else if (r == HTTP_UPDATE_NO_UPDATES) setStatus("server reported no update");
}

static void task(void *) {
  uint32_t lastCheck = 0;
  bool first = true;
  for (;;) {
    uint32_t now = millis();
    bool due = cfg.autoUpdate && ((first && now > FIRST_CHECK_MS) || (!first && now - lastCheck > CHECK_EVERY_MS));
    if (WiFi.status() == WL_CONNECTED && !tftBusy() && (wantCheck || due)) {
      wantCheck = false;
      first = false;
      lastCheck = now;
      check();
      if (due && updaterGet().available) wantInstall = true;   // auto update
    }
    if (WiFi.status() == WL_CONNECTED && !tftBusy() && wantInstall) {
      wantInstall = false;
      install();
    }
    vTaskDelay(pdMS_TO_TICKS(500));
  }
}

void updaterBegin() {
  lock = xSemaphoreCreateMutex();
  info.status = cfg.autoUpdate ? "first check about 1 minute after start" : "automatic updates off";
  xTaskCreate(task, "updater", 10240, nullptr, 1, nullptr);
}
