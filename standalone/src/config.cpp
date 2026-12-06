// Settings stored in NVS flash (Preferences).
#include <Preferences.h>
#include "app.h"

Config cfg;

static Preferences prefs;
static const char *NS = "nspanel";

void configLoad() {
  Config d;  // defaults
  prefs.begin(NS, true);
  cfg.wifiSsid = prefs.getString("ssid", d.wifiSsid);
  cfg.wifiPass = prefs.getString("wpass", d.wifiPass);
  cfg.hostname = prefs.getString("host", d.hostname);
  cfg.adminPass = prefs.getString("apass", d.adminPass);
  cfg.evccUrl = prefs.getString("url", d.evccUrl);
  cfg.loadpoint = prefs.getUChar("lp", d.loadpoint);
  cfg.evccPass = prefs.getString("epass", d.evccPass);
  cfg.evccToken = prefs.getString("etoken", d.evccToken);
  cfg.pollMs = prefs.getUShort("poll", d.pollMs);
  cfg.timeoutS = prefs.getUShort("tout", d.timeoutS);
  cfg.maxKw = prefs.getFloat("maxkw", d.maxKw);
  for (int i = 0; i < MODE_COUNT; i++) {
    String k = String("k") + i;
    cfg.modeEnabled[i] = prefs.getBool((k + "e").c_str(), d.modeEnabled[i]);
    cfg.label[i] = prefs.getString((k + "l").c_str(), d.label[i]);
    cfg.modeApi[i] = prefs.getString((k + "a").c_str(), d.modeApi[i]);
    if (cfg.modeApi[i].isEmpty()) cfg.modeApi[i] = d.modeApi[i];
  }
  cfg.showHomeBatt = prefs.getBool("hbatt", d.showHomeBatt);
  cfg.swapButtons = prefs.getBool("swapbtn", d.swapButtons);
  cfg.powerDecimal = prefs.getBool("pdec", d.powerDecimal);
  cfg.brightness = prefs.getUChar("bright", d.brightness);
  // "autoinst" replaces "autoupd" (default on until 0.4.0): installs only after an explicit opt-in
  cfg.autoUpdate = prefs.getBool("autoinst", d.autoUpdate);
  cfg.season = prefs.getUChar("season", d.season);
  cfg.limitSocSteps = prefs.getString("lsoc", d.limitSocSteps);
  cfg.limitKwhSteps = prefs.getString("lkwh", d.limitKwhSteps);
  prefs.end();
  if (cfg.limitSocSteps.isEmpty()) cfg.limitSocSteps = d.limitSocSteps;
  if (cfg.limitKwhSteps.isEmpty()) cfg.limitKwhSteps = d.limitKwhSteps;

  if (cfg.hostname.isEmpty()) cfg.hostname = d.hostname;
  if (cfg.loadpoint < 1) cfg.loadpoint = 1;
  if (cfg.pollMs < 500) cfg.pollMs = 500;
  if (cfg.maxKw <= 0) cfg.maxKw = d.maxKw;
  if (cfg.brightness < 5 || cfg.brightness > 100) cfg.brightness = d.brightness;
  bool any = false;
  for (bool e : cfg.modeEnabled) any |= e;
  if (!any) for (bool &e : cfg.modeEnabled) e = true;
}

void configSave() {
  prefs.begin(NS, false);
  prefs.putString("ssid", cfg.wifiSsid);
  prefs.putString("wpass", cfg.wifiPass);
  prefs.putString("host", cfg.hostname);
  prefs.putString("apass", cfg.adminPass);
  prefs.putString("url", cfg.evccUrl);
  prefs.putUChar("lp", cfg.loadpoint);
  prefs.putString("epass", cfg.evccPass);
  prefs.putString("etoken", cfg.evccToken);
  prefs.putUShort("poll", cfg.pollMs);
  prefs.putUShort("tout", cfg.timeoutS);
  prefs.putFloat("maxkw", cfg.maxKw);
  for (int i = 0; i < MODE_COUNT; i++) {
    String k = String("k") + i;
    prefs.putBool((k + "e").c_str(), cfg.modeEnabled[i]);
    prefs.putString((k + "l").c_str(), cfg.label[i]);
    prefs.putString((k + "a").c_str(), cfg.modeApi[i]);
  }
  prefs.putBool("hbatt", cfg.showHomeBatt);
  prefs.putBool("swapbtn", cfg.swapButtons);
  prefs.putBool("pdec", cfg.powerDecimal);
  prefs.putUChar("bright", cfg.brightness);
  prefs.putBool("autoinst", cfg.autoUpdate);
  prefs.putUChar("season", cfg.season);
  prefs.remove("autoupd");
  prefs.putString("lsoc", cfg.limitSocSteps);
  prefs.putString("lkwh", cfg.limitKwhSteps);
  prefs.end();
}

void configReset() {
  prefs.begin(NS, false);
  prefs.clear();
  prefs.end();
  cfg = Config();
}
