// Shared types and functions of the standalone NSPanel firmware.
#pragma once
#include <Arduino.h>

// ---------------------------------------------------------------- Board: Sonoff NSPanel EU
constexpr const char *BOARD_NAME = "Sonoff NSPanel EU";
constexpr const char *DEFAULT_HOSTNAME = "nspanel-garage";
constexpr const char *AP_PREFIX = "NSPanelGarage";
constexpr int PIN_NX_TX = 16;       // ESP -> Nextion
constexpr int PIN_NX_RX = 17;       // Nextion -> ESP
constexpr int PIN_NX_POWER = 4;     // low = display on
constexpr int PIN_KEY_LEFT = 14;    // low = pressed
constexpr int PIN_KEY_RIGHT = 27;   // low = pressed
constexpr int PIN_RELAY_1 = 22;     // not used, kept off
constexpr int PIN_RELAY_2 = 19;
constexpr uint32_t NX_BAUD = 115200;  // must match "baud=" in Program.s of the HMI

// ---------------------------------------------------------------- Charge modes
enum Mode : uint8_t { MODE_OFF = 0, MODE_SMART, MODE_NOW, MODE_COUNT };

// ---------------------------------------------------------------- Settings (stored in flash)
enum : uint8_t { SEASON_OFF = 0, SEASON_FESTIVALS = 1, SEASON_ALL = 2 };   // 1 was "always Christmas" up to 0.5.3
struct Config {
  String wifiSsid;
  String wifiPass;
  String hostname = DEFAULT_HOSTNAME;
  String adminPass;                 // web UI (user "admin") and OTA; empty = no protection
  String evccUrl = "http://evcc.local:7070";
  uint8_t loadpoint = 1;            // evcc loadpoint number, 1-based
  String evccPass;                  // evcc admin password, only needed if evcc requires login
  String evccToken;                 // alternatively an evcc API key (Bearer), takes precedence
  uint16_t pollMs = 2000;
  uint16_t timeoutS = 0;            // backlight off after this many seconds, 0 = always on
  float maxKw = 22.0f;              // full scale of the charge bar
  bool modeEnabled[MODE_COUNT] = {true, true, true};
  String label[MODE_COUNT] = {"Aus", "Smart", "Sofort"};
  // evcc mode names; current evcc: off / smart / now (older versions: off / pv / now, plus minpv)
  String modeApi[MODE_COUNT] = {"off", "smart", "now"};
  bool showHomeBatt = true;         // false = no home battery: left column stays empty
  bool powerDecimal = true;         // kW with one decimal ("4,2 kW"); off: whole kW, below 1 kW one decimal
  bool swapButtons = false;         // false: left = mode, right = charge limit; true: swapped
  // charge limit steps of the limit button, cycled in this order (issue #2)
  String limitSocSteps = "50,60,70,80,90,100";   // %, vehicles with known SoC
  String limitKwhSteps = "5,10,20,30,40,0";      // kWh, vehicles without SoC; 0 = no limit
  uint8_t brightness = 80;          // %
  bool autoUpdate = false;
  uint8_t season = 2;               // seasonal decoration, SEASON_* (Spezial-Design)
};
extern Config cfg;
void configLoad();
void configSave();
void configReset();

// ---------------------------------------------------------------- evcc data
struct EvccState {
  bool valid = false;               // last poll succeeded
  float pvW = NAN;
  float chargeW = NAN;
  float battSoc = NAN;
  float battW = NAN;                // evcc: positive = discharging, negative = charging
  float carSoc = NAN;               // NAN while no vehicle is connected
  bool charging = false;
  bool connected = false;
  int phases = 0;
  String vehicle;                   // evcc vehicleTitle of the connected vehicle, empty without one
  int mode = -1;                    // Mode index or -1 = unknown
  float limitSoc = NAN;             // evcc effectiveLimitSoc (%)
  float limitKwh = NAN;             // evcc limitEnergy (kWh), 0 = none
  float chargedWh = NAN;            // evcc chargedEnergy (Wh) of the current session
  String error;                     // last error message, empty if ok
  uint32_t updatedAt = 0;
};
void evccBegin();                   // starts the background poll task
EvccState evccGet();                // thread-safe copy of the latest state
void evccSetMode(int mode);         // queues a mode change
// charge limit kind for the connected vehicle: SoC in % if evcc knows its SoC, else energy in kWh
enum LimitKind : uint8_t { LIMIT_NONE = 0, LIMIT_SOC, LIMIT_KWH };
LimitKind limitKind(const EvccState &s);
// whole number without padding (String(float, 0) pads to width 2: 5 -> " 5")
inline String wholeNum(float v) { return String((long) lroundf(v)); }
// kW for people: whole numbers, one decimal below 1 ("4", "0,4", "0").
String compactNum(float v);
// charged energy in kWh: one decimal, rounded down so the limit only shows once it is really
// reached ("3,2", "0,0"); whole kWh from 20 kWh on ("44"); "-" for NAN
String kwhNum(float kwh);
// power in kW for display and web, following cfg.powerDecimal ("4,2" or "4"; "-" for NAN);
// whole kW from 20 kW on ("22"), because "20,0 kW" is wider than its box
String kwNum(float watts);
void evccSetLimit(LimitKind kind, float value);  // queues a limit change
uint32_t evccVersion();             // increments on every new state
String evccLastCommand();           // result of the last mode change, for the status page
extern String lastInput;            // last button event, for the status page

// ---------------------------------------------------------------- Nextion display
struct UiState {
  int mode = -1;                    // mode shown (optimistic after a button press)
  LimitKind limitKind = LIMIT_NONE; // charge limit shown
  float limit = NAN;
  bool setupMode = false;           // WiFi access point active
  bool updating = false;            // firmware download running
  String setupSsid;
  String ip;
};
void displayBegin();
bool displayLoop();                 // reads display events; true = page reloaded, redraw
void displayRender(const EvccState &s, const UiState &ui);
void displayInvalidate();           // next render draws everything
void backlightSet(uint8_t percent); // 0 = off
String displayInfo();               // for the status page
bool displayDecoTick();             // seasonal decoration, call from loop(); true = redraw the values
bool displayScenes();               // TFT with the full-screen seasonal pictures found
String decoName();                  // motif on screen, "-" = none
bool decoPreview(const String &key); // show this motif regardless of date (RAM only); "" = back to normal
bool clockValid();                  // local time synced via NTP
String clockStr();                  // "06.12.2026 14:05", "" if not synced

// TFT upload (web page streams the file in chunks)
bool tftBegin(uint32_t size, String &err);
bool tftWrite(const uint8_t *data, size_t len, String &err);
bool tftEnd(String &err);
void tftAbort();
bool tftBusy();
uint32_t tftProgress();             // bytes sent
uint32_t tftTotal();                // size of the running upload
String tftInstalledSha();           // SHA-256 of the TFT last uploaded successfully, "" = unknown

// ---------------------------------------------------------------- Buttons
void buttonsBegin();
// presses since the last call: mode button (left) and limit button (right), swapped by cfg.swapButtons
void buttonsTake(int &modePresses, int &limitPresses);

// ---------------------------------------------------------------- Updates from GitHub Releases
struct UpdateInfo {
  String latest;                    // tag of the latest release, e.g. "v0.2.0"
  String url;                       // download URL of its OTA image
  bool available = false;           // newer than FW_VERSION
  String status;                    // last result, for the web page
  uint32_t checkedAt = 0;
  String tftUrl;                    // display TFT of the latest release, "" = none
  String tftSha;                    // its SHA-256 from GitHub, "" = not provided
  String tftStatus;                 // last result of a TFT install from GitHub
};
void updaterBegin();
UpdateInfo updaterGet();
void updaterCheckNow();
void updaterInstallNow();
void updaterInstallTftNow();        // display TFT from the latest release, only on request
bool updaterBusy();                 // firmware download running
bool updaterTftBusy();              // TFT download/upload from GitHub running or queued

// ---------------------------------------------------------------- Web UI + OTA
void webBegin(bool setupMode);
void webLoop();
