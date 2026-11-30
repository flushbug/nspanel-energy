// Firmware updates from GitHub Releases.
//   check:   GET https://api.github.com/repos/<GITHUB_REPO>/releases/latest
//            -> tag_name (e.g. "v0.2.0") and the asset "nspanel-garage-<version>-ota.bin"
//   install: download the asset (GitHub redirects to its asset host) and flash it
// Runs in its own task so the TLS handshakes never block the buttons or the display.
// With auto update on, the panel checks shortly after boot and then every 12 hours
// and installs a newer release right away. TLS is verified against github_ca.h.
// The display TFT of the release ("nspanel-garage.tft") is only installed on request
// from the web page; its SHA-256 (asset "digest") tells whether it differs from the
// TFT on the display (tftInstalledSha(), computed during every upload).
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
constexpr const char *TFT_ASSET = "nspanel-garage.tft";

static SemaphoreHandle_t lock;
static UpdateInfo info;
static volatile bool wantCheck = false, wantInstall = false, busy = false;
static volatile bool wantTft = false, tftRunning = false;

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
void updaterInstallTftNow() { wantTft = true; }
bool updaterBusy() { return busy; }
bool updaterTftBusy() { return wantTft || tftRunning; }

static void setTftStatus(const String &s) {
  Serial.printf("[%lu] tft update: %s\n", millis(), s.c_str());
  xSemaphoreTake(lock, portMAX_DELAY);
  info.tftStatus = s;
  xSemaphoreGive(lock);
}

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
  filter["assets"][0]["digest"] = true;   // "sha256:<hex>"
  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, http.getStream(), DeserializationOption::Filter(filter));
  http.end();
  if (err) {
    setStatus(String("check failed: JSON ") + err.c_str());
    return;
  }
  String tag = doc["tag_name"] | "";
  String url, tftUrl, tftSha;
  for (JsonObjectConst a : doc["assets"].as<JsonArrayConst>()) {
    String n = a["name"] | "";
    if (n.startsWith(ASSET_PREFIX) && n.endsWith(ASSET_SUFFIX)) url = a["browser_download_url"] | "";
    if (n == TFT_ASSET) {
      tftUrl = a["browser_download_url"] | "";
      String d = a["digest"] | "";
      if (d.startsWith("sha256:")) tftSha = d.substring(7);
      tftSha.toLowerCase();
    }
  }
  bool newer = !tag.isEmpty() && versionNum(tag) > versionNum(FW_VERSION);
  xSemaphoreTake(lock, portMAX_DELAY);
  info.latest = tag;
  info.url = url;
  info.tftUrl = tftUrl;
  info.tftSha = tftSha;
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

// Streams the release TFT from GitHub straight into the display (no flash buffer needed).
// While it runs the main loop leaves the display alone (tftBusy()).
static void installTft() {
  UpdateInfo u = updaterGet();
  if (u.tftUrl.isEmpty()) {
    setTftStatus("the latest release has no " + String(TFT_ASSET) + " – check for updates first");
    return;
  }
  setTftStatus("downloading " + String(TFT_ASSET) + " …");
  WiFiClientSecure tls;
  tls.setCACert(GITHUB_ROOT_CAS);
  HTTPClient http;
  http.setTimeout(15000);
  http.useHTTP10(true);   // plain body with Content-Length, no chunked encoding
  http.setFollowRedirects(HTTPC_STRICT_FOLLOW_REDIRECTS);   // GitHub redirects to its asset host
  if (!http.begin(tls, u.tftUrl)) {
    setTftStatus("TFT install failed: invalid URL");
    return;
  }
  http.setUserAgent("nspanel-garage/" FW_VERSION);
  int code = http.GET();
  int len = http.getSize();
  if (code != 200 || len <= 0) {
    setTftStatus("TFT install failed: " + (code == 200 ? String("unknown size")
                  : code > 0 ? "HTTP " + String(code) : HTTPClient::errorToString(code)));
    http.end();
    return;
  }
  String err;
  if (!tftBegin(len, err)) {
    setTftStatus("TFT install failed: " + err);
    http.end();
    return;
  }
  setTftStatus("sending to the display …");
  WiFiClient *stream = http.getStreamPtr();
  static uint8_t buf[2048];
  int got = 0;
  uint32_t lastData = millis();
  bool ok = true;
  while (got < len) {
    size_t avail = stream->available();
    if (!avail) {
      if (millis() - lastData > 20000) { err = "download stalled"; ok = false; break; }
      delay(2);
      continue;
    }
    int n = stream->readBytes(buf, min(avail, sizeof buf));
    if (n <= 0) continue;
    lastData = millis();
    got += n;
    if (!tftWrite(buf, n, err)) { ok = false; break; }
  }
  http.end();
  if (ok) ok = tftEnd(err);
  else tftAbort();
  if (!ok) { setTftStatus("TFT install failed: " + err); return; }
  if (!u.tftSha.isEmpty() && tftInstalledSha() != u.tftSha) setTftStatus("TFT installed, but the checksum differs from GitHub");
  else setTftStatus("TFT installed");
}

static void task(void *) {
  uint32_t lastCheck = 0;
  bool first = true;
  for (;;) {
    uint32_t now = millis();
    // checking only reads the release list; installing needs a click or the opt-in setting
    bool due = (first && now > FIRST_CHECK_MS) || (!first && now - lastCheck > CHECK_EVERY_MS);
    if (WiFi.status() == WL_CONNECTED && !tftBusy() && (wantCheck || due)) {
      wantCheck = false;
      first = false;
      lastCheck = now;
      check();
      if (due && cfg.autoUpdate && updaterGet().available) wantInstall = true;   // opt-in auto update
    }
    if (WiFi.status() == WL_CONNECTED && !tftBusy() && wantInstall) {
      wantInstall = false;
      install();
    }
    if (WiFi.status() == WL_CONNECTED && !tftBusy() && !busy && wantTft) {
      tftRunning = true;
      wantTft = false;
      installTft();
      tftRunning = false;
    }
    vTaskDelay(pdMS_TO_TICKS(500));
  }
}

void updaterBegin() {
  lock = xSemaphoreCreateMutex();
  info.status = "first check about 1 minute after start";
  xTaskCreate(task, "updater", 10240, nullptr, 1, nullptr);
}
