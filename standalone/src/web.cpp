// Local web UI: status, settings, firmware update, Nextion TFT upload. Plus ArduinoOTA and mDNS.
// In setup mode (no WiFi configured or not reachable) the device opens its own
// access point with a captive portal pointing to this page.
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <ESPmDNS.h>
#include <ArduinoOTA.h>
#include <Update.h>
#include "app.h"

#ifndef GITHUB_REPO
#define GITHUB_REPO "flushbug/nspanel-energy"
#endif
#define GITHUB_REPO_STR GITHUB_REPO

static WebServer server(80);
static DNSServer dns;
static bool setup_ = false;
static bool rebootPending = false;
static uint32_t rebootAt = 0;
static String tftError;
static bool tftOk = false;

static String esc(const String &s) {
  String o;
  o.reserve(s.length() + 8);
  for (char c : s) {
    switch (c) {
      case '&': o += "&amp;"; break;
      case '<': o += "&lt;"; break;
      case '>': o += "&gt;"; break;
      case '"': o += "&quot;"; break;
      case '\'': o += "&#39;"; break;
      default: o += c;
    }
  }
  return o;
}

static bool passOk() {
  return setup_ || cfg.adminPass.isEmpty() || server.authenticate("admin", cfg.adminPass.c_str());
}

// Basic auth with user "admin" if an admin password is set (not in setup mode).
static bool authorized() {
  if (passOk()) return true;
  server.requestAuthentication(BASIC_AUTH, "NSPanel Garage");
  return false;
}

static const char HEAD[] PROGMEM = R"HTML(<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>NSPanel Garage</title>
<style>
:root{color-scheme:light dark;--bg:#f5f5f5;--card:#fff;--fg:#222;--mut:#666;--acc:#2196F3;--bd:#ddd}
@media(prefers-color-scheme:dark){:root{--bg:#121212;--card:#1e1e1e;--fg:#eee;--mut:#aaa;--bd:#333}}
body{font-family:system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:16px}
main{max-width:560px;margin:auto}h1{font-size:22px;margin:4px 0 16px}
section{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:12px 16px;margin-bottom:16px}
h2{font-size:16px;margin:4px 0 12px}label{display:block;font-size:14px;color:var(--mut);margin:10px 0 4px}
input[type=text],input[type=password],input[type=number],select{width:100%;box-sizing:border-box;padding:8px;
border:1px solid var(--bd);border-radius:8px;background:var(--bg);color:var(--fg);font-size:15px}
.row{display:grid;grid-template-columns:auto 1fr;gap:6px 10px;align-items:center}
.row label{margin:0}button{padding:9px 16px;border-radius:8px;border:1px solid var(--acc);background:var(--acc);
color:#fff;font-size:15px;cursor:pointer}button.sec{background:transparent;color:var(--acc)}
small{color:var(--mut)}table{width:100%;font-size:14px}td:last-child{text-align:right}
.err{color:#F44336}.ok{color:#4CAF50}progress{width:100%}
</style></head><body><main>)HTML";

static String fmt(float v, const char *unit, float div = 1.0f, int dec = 1) {
  if (isnan(v)) return "–";
  char b[24];   // not String(float, dec): it pads to width dec + 2 (" 5")
  snprintf(b, sizeof b, "%.*f %s", dec, v / div, unit);
  return b;
}
static String num1(float v) {   // form value with a dot, not String(float, 1)
  char b[16];
  snprintf(b, sizeof b, "%.1f", v);
  return b;
}
static String kwStr(float watts) { return isnan(watts) ? String("–") : kwNum(watts) + " kW"; }

static String checked(bool b) { return b ? " checked" : ""; }

static void handleRoot() {
  if (!authorized()) return;
  EvccState s = evccGet();
  String h;
  h.reserve(10000);
  h += FPSTR(HEAD);
  h += "<h1>NSPanel Garage</h1>";

  // ---- status
  h += "<section><h2>Status</h2><table>";
  if (setup_) h += "<tr><td>evcc</td><td>Einrichtung – erst WLAN speichern</td></tr>";
  else h += "<tr><td>evcc</td><td class='" + String(s.valid ? "ok'>verbunden" : "err'>" + esc(s.error)) + "</td></tr>";
  if (s.valid) {
    h += "<tr><td>PV-Leistung</td><td>" + kwStr(s.pvW) + "</td></tr>";
    h += "<tr><td>Ladeleistung</td><td>" + kwStr(s.chargeW) + "</td></tr>";
    h += "<tr><td>Modus</td><td>" + String(s.mode >= 0 ? cfg.modeApi[s.mode].c_str() : "?") + "</td></tr>";
    h += "<tr><td>Fahrzeug</td><td>" + (s.connected ? esc(s.vehicle.isEmpty() ? String("unbekannt") : s.vehicle) + ", " + fmt(s.carSoc, "%", 1, 0) : String("nicht angesteckt")) + "</td></tr>";
    LimitKind lk = limitKind(s);
    h += "<tr><td>Ladelimit</td><td>" + String(lk == LIMIT_SOC ? fmt(s.limitSoc, "%", 1, 0)
                                               : lk == LIMIT_KWH ? (s.limitKwh > 0 ? fmt(s.limitKwh, "kWh", 1, 0) : String("keins (voll)")) + ", geladen " + kwhNum(s.chargedWh / 1000.0f) + " kWh"
                                               : String("–")) + "</td></tr>";
    h += "<tr><td>Hausakku</td><td>" + fmt(s.battSoc, "%", 1, 0) + "</td></tr>";
  }
  h += "<tr><td>Letzte Taste</td><td>" + esc(lastInput) + "</td></tr>";
  h += "<tr><td>Letzter Befehl an evcc</td><td>" + esc(evccLastCommand()) + "</td></tr>";
  h += "<tr><td>Display</td><td>" + displayInfo() + "</td></tr>";
  h += "<tr><td>IP</td><td>" + (setup_ ? WiFi.softAPIP().toString() : WiFi.localIP().toString()) + "</td></tr>";
  if (!setup_) h += "<tr><td>Uhrzeit</td><td>" + (clockValid() ? clockStr() : String("noch nicht synchronisiert")) + "</td></tr>";
  if (!setup_) h += "<tr><td>Spezial-Design</td><td>" + decoName() + "</td></tr>";
  h += "<tr><td>Firmware</td><td>" FW_VERSION "</td></tr>";
  h += "</table></section>";

  // ---- settings
  h += "<form method='post' action='/save'>";
  h += "<section><h2>WLAN</h2>";
  h += "<label>SSID</label><input type='text' name='ssid' value='" + esc(cfg.wifiSsid) + "'>";
  h += "<label>Passwort</label><input type='password' name='wpass' placeholder='unverändert'>";
  h += "<label>Hostname</label><input type='text' name='host' value='" + esc(cfg.hostname) + "'>";
  h += "<small>Erreichbar als http://" + esc(cfg.hostname) + ".local</small></section>";

  h += "<section><h2>evcc</h2>";
  h += "<label>evcc-Adresse</label><input type='text' name='url' value='" + esc(cfg.evccUrl) + "' placeholder='http://192.168.1.10:7070'>";
  h += "<label>Ladepunkt-Nummer</label><input type='number' min='1' max='10' name='lp' value='" + String(cfg.loadpoint) + "'>";
  h += "<label>evcc-Admin-Passwort (nur falls evcc einen Login verlangt)</label><input type='password' name='epass' placeholder='" + String(cfg.evccPass.isEmpty() ? "nicht gesetzt" : "unverändert") + "'>";
  h += "<label>oder evcc-API-Key</label><input type='password' name='etoken' placeholder='" + String(cfg.evccToken.isEmpty() ? "nicht gesetzt" : "unverändert") + "'>";
  h += "<label>Abfrageintervall (ms)</label><input type='number' min='500' max='60000' step='100' name='poll' value='" + String(cfg.pollMs) + "'>";
  h += "</section>";

  h += "<section><h2>Anzeige</h2>";
  h += "<label>Helligkeit (%)</label><input type='number' min='5' max='100' name='bright' value='" + String(cfg.brightness) + "'>";
  h += "<label>Display aus nach (s, 0 = immer an)</label><input type='number' min='0' max='3600' name='tout' value='" + String(cfg.timeoutS) + "'>";
  h += "<label>Vollausschlag des Ladebalkens (kW)</label><input type='number' min='1' max='100' step='0.1' name='maxkw' value='" + num1(cfg.maxKw) + "'>";
  {
    static const char *opt[] = {"aus", "nur Feste (Ostern, Halloween, Advent, Weihnachten …)", "Jahreszeiten und Feste"};
    h += "<label>Spezial-Design</label><select name='sdes'>";
    for (int i : {2, 1, 0}) h += String("<option value='") + i + "'" + (cfg.season == i ? " selected" : "") + ">" + opt[i] + "</option>";
    h += "</select>";
  }
  h += "<div class='row' style='margin-top:10px'><input type='checkbox' name='hbatt' value='1' id='hb'" + checked(cfg.showHomeBatt) + "><label for='hb'>Hausakku anzeigen</label>";
  h += "<input type='checkbox' name='pdec' value='1' id='pd'" + checked(cfg.powerDecimal) + "><label for='pd'>Leistung mit Nachkommastelle (4,2 kW, ab 20 kW ohne; aus: 4 kW, unter 1 kW 0,4 kW)</label>";
  h += "<input type='checkbox' name='swapbtn' value='1' id='sb'" + checked(cfg.swapButtons) + "><label for='sb'>Tasten tauschen (links = Ladelimit, rechts = Modus)</label>";
  h += "<input type='checkbox' name='autoinst' value='1' id='au'" + checked(cfg.autoUpdate) + "><label for='au'>Neue Firmware von GitHub automatisch installieren (sonst nur per Knopf unter <i>Updates</i>)</label></div>";
  h += "<label>Ladelimit-Stufen in % (Fahrzeug mit Ladestand), durch Komma getrennt</label><input type='text' name='lsoc' value='" + esc(cfg.limitSocSteps) + "' placeholder='50,60,70,80,90,100'>";
  h += "<label>Ladelimit-Stufen in kWh (Fahrzeug ohne Ladestand), 0 = kein Limit</label><input type='text' name='lkwh' value='" + esc(cfg.limitKwhSteps) + "' placeholder='5,10,20,30,40,0'>";
  h += "<small>Die rechte Taste schaltet in dieser Reihenfolge weiter, nach der letzten Stufe wieder zur ersten. "
       "evcc setzt das Limit beim Abstecken zurück.</small>";
  h += "<label>Modi (Haken = per Taste erreichbar), Beschriftung, evcc-Name</label><div class='row'>";
  for (int i = 0; i < MODE_COUNT; i++) {
    h += "<input type='checkbox' name='m" + String(i) + "e' value='1'" + checked(cfg.modeEnabled[i]) + ">";
    h += "<input type='text' name='m" + String(i) + "l' value='" + esc(cfg.label[i]) + "' placeholder='Beschriftung'>";
    h += "<input type='text' name='m" + String(i) + "a' value='" + esc(cfg.modeApi[i]) + "' placeholder='evcc-Name' style='grid-column:2'>";
  }
  h += "</div></section>";

  h += "<section><h2>Sicherheit</h2>";
  h += "<label>Admin-Passwort für diese Seite und OTA (Benutzer: admin)</label><input type='password' name='apass' placeholder='" + String(cfg.adminPass.isEmpty() ? "nicht gesetzt – Seite ist im Netz offen" : "unverändert") + "'>";
  h += "<div class='row' style='margin-top:8px'><input type='checkbox' name='aclear' value='1' id='ac'><label for='ac'>Admin-Passwort entfernen</label></div>";
  h += "</section><p><button type='submit'>Speichern</button></p></form>";

  // ---- updates from GitHub
  if (!setup_) {
    UpdateInfo u = updaterGet();
    h += "<section><h2>Updates</h2><table>";
    h += "<tr><td>Installiert</td><td>" FW_VERSION "</td></tr>";
    h += "<tr><td>Neueste auf GitHub</td><td>" + esc(u.latest.isEmpty() ? String("–") : u.latest) + "</td></tr>";
    h += "<tr><td>Status</td><td>" + esc(u.status) + "</td></tr>";
    h += String("<tr><td>Installation</td><td>") +
         (cfg.autoUpdate ? "<b>automatisch</b> (Prüfung alle 12 Stunden)" : "nur per Knopf") + "</td></tr>";
    // display TFT: compare the checksum of the release TFT with the one on the display
    String inst = tftInstalledSha();
    bool tftOffer = false;
    String tftState;
    if (updaterTftBusy()) {
      uint32_t total = tftTotal();
      tftState = tftBusy() && total ? "wird übertragen: " + String(tftProgress() * 100 / total) + " %" : "wird geladen …";
      h.replace("<title>", "<meta http-equiv='refresh' content='3'><title>");   // live progress
    } else if (u.tftUrl.isEmpty()) {
      tftState = u.checkedAt ? "kein TFT im Release" : "–";
    } else if (inst.isEmpty()) {
      tftState = "Stand unbekannt";
      tftOffer = true;
    } else if (u.tftSha.isEmpty()) {
      tftState = "keine Prüfsumme im Release";
      tftOffer = true;
    } else if (inst == u.tftSha) {
      tftState = "<span class='ok'>aktuell</span>";
    } else {
      tftState = "<b>neues TFT verfügbar</b>";
      tftOffer = true;
    }
    h += "<tr><td>Display-TFT</td><td>" + tftState + "</td></tr>";
    if (!u.tftStatus.isEmpty()) h += "<tr><td>TFT-Status</td><td>" + esc(u.tftStatus) + "</td></tr>";
    h += "</table>";
    h += "<p><form method='post' action='/upd/check' style='display:inline'><button class='sec'>Jetzt prüfen</button></form> ";
    if (u.available) h += "<form method='post' action='/upd/install' style='display:inline'><button>" + esc(u.latest) + " installieren</button></form> ";
    if (tftOffer && !u.available)
      h += "<form method='post' action='/upd/tft' style='display:inline' onsubmit=\"return confirm('Das Display bleibt während der Übertragung bis zu 15 Minuten dunkel. Fortfahren?')\"><button>TFT von GitHub installieren</button></form>";
    h += "</p>";
    if (tftOffer && u.available) h += "<p><small>Neues Display-TFT verfügbar: erst die Firmware aktualisieren, danach hier das TFT installieren.</small></p>";
    h += "<small>Quelle: github.com/" GITHUB_REPO_STR "/releases. Das Panel prüft alle 12 Stunden, installiert aber nur per Knopf – außer die automatische Installation ist oben unter <i>Anzeige</i> eingeschaltet. "
         "Das Display-TFT wird nie automatisch installiert.</small></section>";
  }

  // ---- TFT + firmware
  h += R"HTML(<section><h2>Display-TFT hochladen</h2>
<input type='file' id='tft' accept='.tft'><p><button type='button' onclick='upTft()'>TFT hochladen</button></p>
<progress id='tp' value='0' max='1' hidden></progress><p id='tm'></p>
<small>nspanel-garage.tft aus dem Nextion Editor (siehe HMI-SETUP.md). Dauert mit den Szenen des Spezial-Designs bis zu 15 Minuten;
das Display startet danach neu.</small></section>
<script>
function upTft(){var f=document.getElementById('tft').files[0];if(!f)return;
var p=document.getElementById('tp'),m=document.getElementById('tm'),x=new XMLHttpRequest(),d=new FormData();
d.append('tft',f);p.hidden=false;m.textContent='Übertrage …';
x.upload.onprogress=function(e){if(e.lengthComputable)p.value=e.loaded/e.total};
x.onload=function(){m.textContent=x.responseText};x.onerror=function(){m.textContent='Verbindung abgebrochen'};
x.open('POST','/tft?size='+f.size);x.send(d)}
</script>)HTML";
  h += "<section><h2>Firmware-Update</h2><form method='post' action='/update' enctype='multipart/form-data'>";
  h += "<input type='file' name='fw' accept='.bin'><p><button type='submit'>Hochladen und installieren</button></p></form>";
  h += "<small>nspanel-garage-…-ota.bin aus standalone/bin/.</small></section>";

  h += "<section><h2>Gerät</h2><form method='post' action='/reboot' style='display:inline'><button class='sec'>Neustart</button></form> ";
  h += "<form method='post' action='/reset' style='display:inline' onsubmit=\"return confirm('Alle Einstellungen löschen?')\"><button class='sec'>Werkseinstellungen</button></form></section>";
  h += "</main></body></html>";
  server.send(200, "text/html; charset=utf-8", h);
}

static void message(const String &title, const String &text, int reloadS = 0) {
  String h = FPSTR(HEAD);
  if (reloadS > 0) h.replace("<title>", "<meta http-equiv='refresh' content='" + String(reloadS) + ";url=/'><title>");
  h += "<h1>" + title + "</h1><section><p>" + text + "</p><p><a href='/'>Zurück</a></p></section></main></body></html>";
  server.send(200, "text/html; charset=utf-8", h);
}

static void scheduleReboot() {
  rebootPending = true;
  rebootAt = millis() + 1500;
}

static void handleSave() {
  if (!authorized()) return;
  String oldSsid = cfg.wifiSsid, oldHost = cfg.hostname;
  bool wifiChanged = false;

  auto arg = [](const char *n) { String v = server.arg(n); v.trim(); return v; };
  if (server.hasArg("ssid")) cfg.wifiSsid = arg("ssid");
  if (!arg("wpass").isEmpty()) { cfg.wifiPass = server.arg("wpass"); wifiChanged = true; }
  if (!arg("host").isEmpty()) cfg.hostname = arg("host");
  if (server.hasArg("url")) cfg.evccUrl = arg("url");
  cfg.loadpoint = constrain(arg("lp").toInt(), 1, 10);
  if (!arg("epass").isEmpty()) cfg.evccPass = server.arg("epass");
  if (!arg("etoken").isEmpty()) cfg.evccToken = arg("etoken");
  cfg.pollMs = constrain(arg("poll").toInt(), 500, 60000);
  cfg.timeoutS = constrain(arg("tout").toInt(), 0, 3600);
  cfg.brightness = constrain(arg("bright").toInt(), 5, 100);
  float mk = arg("maxkw").toFloat();
  if (mk > 0) cfg.maxKw = mk;
  cfg.showHomeBatt = server.hasArg("hbatt");
  cfg.swapButtons = server.hasArg("swapbtn");
  cfg.powerDecimal = server.hasArg("pdec");
  cfg.autoUpdate = server.hasArg("autoinst");
  if (server.hasArg("sdes")) cfg.season = constrain(arg("sdes").toInt(), 0, 2);
  // limit steps: keep only numbers in range, ignore an empty or invalid list
  bool badSteps = false;
  auto steps = [&](const char *n, int lo, int hi, String &dst) {
    String in = arg(n), out;
    if (in.isEmpty()) return;   // empty field: keep the current list
    int from = 0;
    while (from <= (int) in.length()) {
      int comma = in.indexOf(',', from);
      if (comma < 0) comma = in.length();
      String t = in.substring(from, comma);
      t.trim();
      bool ok = !t.isEmpty() && (t.toInt() > 0 || t == "0") && t.toInt() >= lo && t.toInt() <= hi;
      if (ok) out += (out.isEmpty() ? "" : ",") + String(t.toInt());
      else if (!t.isEmpty()) badSteps = true;
      from = comma + 1;
    }
    if (!out.isEmpty()) dst = out;
    else badSteps = true;
  };
  steps("lsoc", 1, 100, cfg.limitSocSteps);
  steps("lkwh", 0, 200, cfg.limitKwhSteps);
  bool any = false;
  for (int i = 0; i < MODE_COUNT; i++) {
    String k = String("m") + i;
    cfg.modeEnabled[i] = server.hasArg(k + "e");
    any |= cfg.modeEnabled[i];
    if (server.hasArg(k + "l")) cfg.label[i] = arg((k + "l").c_str());
    if (server.hasArg(k + "a") && !arg((k + "a").c_str()).isEmpty()) cfg.modeApi[i] = arg((k + "a").c_str());
  }
  if (!any) for (bool &e : cfg.modeEnabled) e = true;
  if (server.hasArg("aclear")) cfg.adminPass = "";
  else if (!arg("apass").isEmpty()) cfg.adminPass = server.arg("apass");
  configSave();
  displayInvalidate();   // labels may have changed

  wifiChanged |= cfg.wifiSsid != oldSsid || cfg.hostname != oldHost;
  if (setup_ || wifiChanged) {
    message("Gespeichert", "Das Panel startet neu und verbindet sich mit <b>" + esc(cfg.wifiSsid) +
            "</b>. Danach http://" + esc(cfg.hostname) + ".local öffnen.");
    scheduleReboot();
  } else {
    message("Gespeichert", badSteps ? String("Die Einstellungen sind aktiv. <b>Ungültige Ladelimit-Stufen wurden ignoriert</b> "
                                             "(erlaubt: ganze Zahlen, % 1–100, kWh 0–200), es gilt: ") +
                                      esc(cfg.limitSocSteps) + " % / " + esc(cfg.limitKwhSteps) + " kWh."
                                    : String("Die Einstellungen sind aktiv."), badSteps ? 0 : 2);
  }
}

static void handleUpdateDone() {
  if (!authorized()) return;
  if (Update.hasError()) {
    message("Update fehlgeschlagen", esc(Update.errorString()));
  } else {
    message("Update installiert", "Das Panel startet mit der neuen Firmware neu.", 15);
    scheduleReboot();
  }
}

static void handleUpdateUpload() {
  if (!passOk()) return;
  HTTPUpload &up = server.upload();
  if (up.status == UPLOAD_FILE_START) {
    Update.begin(UPDATE_SIZE_UNKNOWN);
  } else if (up.status == UPLOAD_FILE_WRITE) {
    Update.write(up.buf, up.currentSize);
  } else if (up.status == UPLOAD_FILE_END) {
    Update.end(true);
  } else if (up.status == UPLOAD_FILE_ABORTED) {
    Update.abort();
  }
}

// TFT: the browser sends the file size in the URL, the display needs it up front
static void handleTftUpload() {
  if (!passOk()) return;
  HTTPUpload &up = server.upload();
  if (up.status == UPLOAD_FILE_START) {
    tftError = "";
    tftOk = tftBegin(server.arg("size").toInt(), tftError);
  } else if (up.status == UPLOAD_FILE_WRITE) {
    if (tftOk && !tftWrite(up.buf, up.currentSize, tftError)) {
      tftOk = false;
      tftAbort();
    }
  } else if (up.status == UPLOAD_FILE_END) {
    if (tftOk) tftOk = tftEnd(tftError);
  } else if (up.status == UPLOAD_FILE_ABORTED) {
    tftOk = false;
    tftError = "Übertragung abgebrochen";
    tftAbort();
  }
}

static void handleTftDone() {
  if (!authorized()) return;
  server.send(200, "text/plain; charset=utf-8",
              tftOk ? "TFT übertragen – das Display startet neu." : "Fehler: " + tftError);
}

void webBegin(bool setupMode) {
  setup_ = setupMode;
  if (setup_) {
    dns.start(53, "*", WiFi.softAPIP());   // captive portal: every name points to us
  } else {
    MDNS.begin(cfg.hostname.c_str());
    MDNS.addService("http", "tcp", 80);
  }

  server.on("/", HTTP_GET, handleRoot);
  server.on("/save", HTTP_POST, handleSave);
  server.on("/update", HTTP_POST, handleUpdateDone, handleUpdateUpload);
  server.on("/tft", HTTP_POST, handleTftDone, handleTftUpload);
  server.on("/upd/check", HTTP_POST, [] {
    if (!authorized()) return;
    updaterCheckNow();
    message("Prüfe auf Updates", "Ergebnis in ein paar Sekunden auf der Startseite.", 5);
  });
  server.on("/upd/install", HTTP_POST, [] {
    if (!authorized()) return;
    updaterInstallNow();
    message("Update wird installiert", "Das Panel lädt die neue Firmware von GitHub und startet danach neu (etwa 1 Minute).", 60);
  });
  server.on("/upd/tft", HTTP_POST, [] {
    if (!authorized()) return;
    if (tftBusy() || updaterTftBusy()) {
      message("Läuft bereits", "Es wird gerade schon ein TFT übertragen.", 3);
      return;
    }
    updaterInstallTftNow();
    message("Display-TFT wird installiert",
            "Das Panel lädt das TFT von GitHub und überträgt es ans Display (bis zu 15 Minuten, das Display ist so lange dunkel). "
            "Fortschritt auf der Startseite.", 3);
  });
  // test helper: /saison?m=0|1|2 sets the option, /saison?motiv=herbst shows a motif regardless of the
  // date until /saison?motiv= or a restart (keys: see season_data.h, "advent" = four candles)
  server.on("/saison", HTTP_GET, [] {
    if (!authorized()) return;
    if (server.hasArg("m")) {
      int m = server.arg("m").toInt();
      if (m >= 0 && m <= 2) { cfg.season = m; configSave(); }
    }
    String err;
    if (server.hasArg("motiv") && !decoPreview(server.arg("motiv"))) err = "unbekanntes Motiv\n";
    static const char *names[] = {"aus", "nur Feste", "Jahreszeiten und Feste"};
    server.send(200, "text/plain; charset=utf-8",
                err + "Einstellung: " + names[cfg.season % 3] + "\nTFT mit Szenen: " + (displayScenes() ? "ja" : "nein") + "\nMotiv: " + decoName() + " (Wechsel innerhalb von 2 s)");
  });
  server.on("/reboot", HTTP_POST, [] {
    if (!authorized()) return;
    message("Neustart", "Das Panel startet neu.", 10);
    scheduleReboot();
  });
  server.on("/reset", HTTP_POST, [] {
    if (!authorized()) return;
    configReset();
    message("Zurückgesetzt", "Alle Einstellungen gelöscht. Das Panel startet im Einrichtungsmodus.");
    scheduleReboot();
  });
  server.onNotFound([] {
    // captive portal checks land here; an absolute URL makes the phone open the settings page
    String ip = setup_ ? WiFi.softAPIP().toString() : WiFi.localIP().toString();
    server.sendHeader("Location", "http://" + ip + "/", true);
    server.sendHeader("Cache-Control", "no-cache");
    server.send(302, "text/plain", "");
  });
  server.begin();

  if (!setup_) {
    ArduinoOTA.setHostname(cfg.hostname.c_str());
    if (!cfg.adminPass.isEmpty()) ArduinoOTA.setPassword(cfg.adminPass.c_str());
    ArduinoOTA.begin();
  }
}

void webLoop() {
  if (setup_) dns.processNextRequest();
  else ArduinoOTA.handle();
  server.handleClient();
  if (rebootPending && (int32_t) (millis() - rebootAt) > 0) ESP.restart();
}
