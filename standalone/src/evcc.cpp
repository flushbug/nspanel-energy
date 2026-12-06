// evcc REST API client, runs in its own FreeRTOS task so that slow HTTP
// requests never block the knob or the display.
//   read:  GET  <url>/api/state
//   write: POST <url>/api/loadpoints/<n>/mode/<mode>
//          POST <url>/api/loadpoints/<n>/limitsoc/<%>       (session limit, cleared on disconnect)
//          POST <url>/api/loadpoints/<n>/limitenergy/<kWh>  (vehicles without SoC, 0 = none)
//   auth:  Bearer API key, or POST <url>/api/auth/login {"password": ...} -> cookie "auth"
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "app.h"

static SemaphoreHandle_t lock;
static EvccState state;
static volatile uint32_t version = 0;
static volatile int pendingMode = -1;
static volatile LimitKind pendingLimitKind = LIMIT_NONE;
static volatile float pendingLimit = 0;
static String authCookie;
static String lastCommand = "none yet";

String evccLastCommand() {
  if (!lock) return lastCommand;
  xSemaphoreTake(lock, portMAX_DELAY);
  String c = lastCommand;
  xSemaphoreGive(lock);
  return c;
}

EvccState evccGet() {
  if (!lock) return state;   // setup mode: client not started, nothing polled yet
  xSemaphoreTake(lock, portMAX_DELAY);
  EvccState copy = state;
  xSemaphoreGive(lock);
  return copy;
}

uint32_t evccVersion() { return version; }

void evccSetMode(int mode) { pendingMode = mode; }

// value and kind belong together: set and taken under the lock, so a press while the task
// takes the previous one can neither be lost nor be sent with the other kind
void evccSetLimit(LimitKind kind, float value) {
  if (!lock) return;
  xSemaphoreTake(lock, portMAX_DELAY);
  pendingLimit = value;
  pendingLimitKind = kind;
  xSemaphoreGive(lock);
}

String compactNum(float v) {
  if (isnan(v)) return "-";
  float a = fabsf(v);
  if (a < 0.05f) return "0";
  char b[16];
  if (a < 0.95f) snprintf(b, sizeof b, "%s%.1f", v < 0 ? "-" : "", roundf(a * 10.0f) / 10.0f);
  else snprintf(b, sizeof b, "%s%ld", v < 0 ? "-" : "", (long) roundf(a));
  for (char *p = b; *p; p++) if (*p == '.') *p = ',';
  return b;
}

String kwhNum(float kwh) {
  if (isnan(kwh)) return "-";
  if (kwh < 0) kwh = 0;
  char b[16];
  // tenths as integers: floorf(3.2f * 10) can give 31 because 3.2f is 3.19999...
  long tenths = (long) floorf(kwh * 10.0f + 0.001f);
  if (tenths >= 1000) snprintf(b, sizeof b, "%ld", tenths / 10);   // "100,0 kWh" does not fit
  else snprintf(b, sizeof b, "%ld,%ld", tenths / 10, tenths % 10);
  return b;
}

String kwNum(float watts) {
  if (isnan(watts)) return "-";
  if (!cfg.powerDecimal) return compactNum(watts / 1000.0f);
  char b[16];
  snprintf(b, sizeof b, "%.1f", fabsf(watts) < 50 ? 0.0f : watts / 1000.0f);
  for (char *p = b; *p; p++) if (*p == '.') *p = ',';
  return b;
}

LimitKind limitKind(const EvccState &s) {
  if (!s.valid || !s.connected) return LIMIT_NONE;
  return isnan(s.carSoc) ? LIMIT_KWH : LIMIT_SOC;
}

static String baseUrl() {
  String u = cfg.evccUrl;
  u.trim();
  while (u.endsWith("/")) u.remove(u.length() - 1);
  if (!u.startsWith("http://") && !u.startsWith("https://")) u = "http://" + u;
  return u;
}

static void addAuth(HTTPClient &http) {
  if (!cfg.evccToken.isEmpty()) http.addHeader("Authorization", "Bearer " + cfg.evccToken);
  else if (!authCookie.isEmpty()) http.addHeader("Cookie", authCookie);
}

static bool login() {
  if (cfg.evccPass.isEmpty()) return false;
  HTTPClient http;
  http.setTimeout(3000);
  if (!http.begin(baseUrl() + "/api/auth/login")) return false;
  const char *keys[] = {"Set-Cookie"};
  http.collectHeaders(keys, 1);
  http.addHeader("Content-Type", "application/json");
  JsonDocument body;
  body["password"] = cfg.evccPass;
  String payload;
  serializeJson(body, payload);
  int code = http.POST(payload);
  String cookie = http.header("Set-Cookie");
  http.end();
  int semi = cookie.indexOf(';');
  if (semi > 0) cookie = cookie.substring(0, semi);
  if (code == 200 && cookie.startsWith("auth=")) {
    authCookie = cookie;
    return true;
  }
  authCookie = "";
  return false;
}

static int modeIndex(const char *m) {
  if (!m) return -1;
  for (int i = 0; i < MODE_COUNT; i++)
    if (cfg.modeApi[i] == m) return i;
  // older evcc: pv and minpv are the solar modes
  if (!strcmp(m, "pv") || !strcmp(m, "minpv")) return MODE_SMART;
  return -1;
}

static float num(JsonVariantConst v) { return v.is<float>() ? v.as<float>() : NAN; }

static void poll() {
  EvccState next;
  if (WiFi.status() != WL_CONNECTED) {
    next.error = "no WiFi";
  } else {
    HTTPClient http;
    http.setTimeout(3000);
    http.useHTTP10(true);  // no chunked encoding, so the body can be streamed into the parser
    if (!http.begin(baseUrl() + "/api/state")) {
      next.error = "invalid evcc URL";
    } else {
      addAuth(http);
      int code = http.GET();
      if (code != 200) {
        next.error = code > 0 ? "HTTP " + String(code) : HTTPClient::errorToString(code);
      } else {
        // only keep the fields we need; the full state is far too large for the C3
        JsonDocument filter;
        for (JsonObject f : {filter.to<JsonObject>(), filter["result"].to<JsonObject>()}) {
          f["pvPower"] = true;
          f["batterySoc"] = true;     // evcc before ~0.300
          f["batteryPower"] = true;
          f["battery"]["soc"] = true;  // current evcc: battery { soc, power }
          f["battery"]["power"] = true;
          JsonObject lp = f["loadpoints"].add<JsonObject>();
          for (const char *k : {"chargePower", "charging", "connected", "mode", "phasesActive", "vehicleSoc",
                                "vehicleTitle", "vehicleName", "effectiveLimitSoc", "limitEnergy", "chargedEnergy"})
            lp[k] = true;
          f["vehicles"]["*"]["features"] = true;  // "Offline" = vehicle without API, no SoC
        }
        JsonDocument doc;
        DeserializationError err = deserializeJson(doc, http.getStream(), DeserializationOption::Filter(filter));
        if (err) {
          next.error = String("JSON: ") + err.c_str();
        } else {
          // evcc before 0.200 wraps the state in "result"
          JsonObjectConst root = doc["result"].is<JsonObject>() ? doc["result"].as<JsonObjectConst>()
                                                                : doc.as<JsonObjectConst>();
          next.pvW = num(root["pvPower"]);
          JsonObjectConst batt = root["battery"];
          next.battSoc = batt ? num(batt["soc"]) : num(root["batterySoc"]);
          next.battW = batt ? num(batt["power"]) : num(root["batteryPower"]);
          JsonArrayConst lps = root["loadpoints"];
          int idx = cfg.loadpoint - 1;
          if (idx < 0 || idx >= (int) lps.size()) {
            next.error = "loadpoint " + String(cfg.loadpoint) + " not found";
          } else {
            JsonObjectConst lp = lps[idx];
            next.chargeW = num(lp["chargePower"]);
            next.charging = lp["charging"] | false;
            next.connected = lp["connected"] | false;
            next.phases = lp["phasesActive"] | 0;
            next.carSoc = next.connected ? num(lp["vehicleSoc"]) : NAN;
            if (next.connected) {
              next.vehicle = lp["vehicleTitle"] | "";
              if (next.vehicle.isEmpty()) next.vehicle = lp["vehicleName"] | "";
              // guest vehicles and vehicles without API (feature "Offline") report vehicleSoc 0:
              // hide the car column, the charge limit is then set in kWh
              const char *name = lp["vehicleName"] | "";
              if (!*name && !(next.carSoc > 0)) next.carSoc = NAN;   // guest vehicle
              else
                for (JsonVariantConst ft : root["vehicles"][name]["features"].as<JsonArrayConst>())
                  if (strcmp(ft | "", "Offline") == 0) next.carSoc = NAN;
              next.limitSoc = num(lp["effectiveLimitSoc"]);
              next.limitKwh = num(lp["limitEnergy"]);
              next.chargedWh = num(lp["chargedEnergy"]);
            }
            next.mode = modeIndex(lp["mode"]);
            next.valid = true;
          }
        }
      }
      http.end();
    }
  }
  next.updatedAt = millis();
  xSemaphoreTake(lock, portMAX_DELAY);
  state = next;
  xSemaphoreGive(lock);
  version++;
}

// POST <url>/api/loadpoints/<n>/<what>, result shown on the status page
static bool postLoadpoint(const String &what) {
  String url = baseUrl() + "/api/loadpoints/" + String(cfg.loadpoint) + "/" + what;
  for (int attempt = 0; attempt < 2; attempt++) {
    HTTPClient http;
    http.setTimeout(3000);
    if (!http.begin(url)) return false;
    addAuth(http);
    int code = http.POST("");
    http.end();
    String result = what + ": " + (code > 0 ? "HTTP " + String(code) : HTTPClient::errorToString(code));
    Serial.printf("[%lu] evcc %s\n", millis(), result.c_str());
    xSemaphoreTake(lock, portMAX_DELAY);
    lastCommand = result;
    xSemaphoreGive(lock);
    if (code == 200) return true;
    if (code == 401 && attempt == 0 && cfg.evccToken.isEmpty() && login()) continue;
    return false;
  }
  return false;
}

static void task(void *) {
  uint32_t lastPoll = 0;
  for (;;) {
    int m = pendingMode;
    if (m >= 0) {
      pendingMode = -1;
      postLoadpoint("mode/" + cfg.modeApi[m]);
      lastPoll = 0;  // show the result right away
    }
    xSemaphoreTake(lock, portMAX_DELAY);
    LimitKind k = pendingLimitKind;
    float v = pendingLimit;
    pendingLimitKind = LIMIT_NONE;
    xSemaphoreGive(lock);
    if (k != LIMIT_NONE) {
      postLoadpoint(String(k == LIMIT_SOC ? "limitsoc/" : "limitenergy/") + wholeNum(v));
      lastPoll = 0;
    }
    if (lastPoll == 0 || millis() - lastPoll >= cfg.pollMs) {
      lastPoll = millis();
      poll();
    }
    vTaskDelay(pdMS_TO_TICKS(50));
  }
}

void evccBegin() {
  lock = xSemaphoreCreateMutex();
  xTaskCreate(task, "evcc", 8192, nullptr, 1, nullptr);
}
