// Runs the real display code against a model of the display: 115200 baud, 1024 byte input buffer,
// drawing takes time. Prints every executed command; "!OVERFLOW" if the buffer would have overrun.
// usage: sim <new|old|mute> <motif|-> <state> <slowness>
#include "app.h"
#include <cstdlib>
uint32_t simNow = 1000;
HardwareSerial Serial, Serial2;
Config cfg;

int main(int argc, char **argv) {
  if (argc == 2) {                     // number formats: "watts:text", "Wh:text"
    for (int dec : {1, 0})
      for (float w : {0.f, 40.f, 400.f, 4200.f, 11000.f, 19900.f, 19949.f, 19960.f, 20000.f, 20400.f, 22000.f, 99960.f, 150000.f, NAN}) {
        cfg.powerDecimal = dec;
        printf("%s ", kwNum(w).c_str());
      }
    for (float k : {0.f, 3.2f, 19.99f, 20.f, 44.4f, 104.5f}) printf("%s ", kwhNum(k).c_str());
    return 0;
  }
  std::string tft = argv[1], motif = argv[2], state = argv[3];
  double slow = atof(argv[4]), busy = 0, credit = 0;
  std::string in;                      // input buffer of the display
  size_t peak = 0;
  EvccState s; UiState ui;
  s.valid = s.connected = true; s.updatedAt = 1; s.pvW = 7400; s.chargeW = 11000; s.charging = true; s.phases = 3;
  s.battSoc = 65; s.carSoc = 42; s.vehicle = "Zoe"; s.mode = ui.mode = 1; ui.limitKind = LIMIT_SOC; ui.limit = 80;
  if (state == "idle") { s.charging = false; s.chargeW = 0; s.phases = 0; s.battSoc = NAN; s.carSoc = NAN; s.vehicle = ""; ui.limitKind = LIMIT_NONE; ui.limit = NAN; }
  if (state == "kwh") { s.phases = 1; s.carSoc = NAN; s.chargedWh = 3400; ui.limitKind = LIMIT_KWH; ui.limit = 10; s.vehicle = "Mein Elektroauto"; s.battSoc = 15; ui.mode = 2; }
  if (state == "full") { s.carSoc = NAN; s.chargedWh = 44400; ui.limitKind = LIMIT_KWH; ui.limit = 0; ui.mode = 0; cfg.swapButtons = true; }
  if (state == "big") { s.pvW = 20400; s.chargeW = 22000; }
  if (state == "off") cfg.season = SEASON_OFF;
  displayBegin();
  if (motif != "-") decoPreview(motif.c_str());
  bool dirty = true;
  EvccState cur = s; UiState cui = ui;
  if (state == "change") { cur.carSoc = NAN; cur.battSoc = NAN; cur.charging = false; cur.vehicle = "Corsa"; }
  auto reply = [&](std::initializer_list<int> b) { for (int c : b) Serial2.rx += (char) c; Serial2.rx += "\xff\xff\xff"; };
  uint32_t end = simNow + 14000;
  for (uint32_t t = simNow; t < end; t++) {
    simNow = t;
    credit = std::min(credit + 11.52, 12.0);                // UART
    while (credit >= 1 && !Serial2.tx.empty()) { in += Serial2.tx[0]; Serial2.tx.erase(0, 1); credit--; }
    peak = std::max(peak, in.size());
    if (in.size() > 1024) { printf("!OVERFLOW %u\n", t); return 2; }
    while (busy <= 0) {                                       // display
      size_t e = in.find("\xff\xff\xff");
      if (e == std::string::npos) break;
      std::string c = in.substr(0, e);
      in.erase(0, e + 3);
      if (c.empty()) continue;
      printf("%u %s\n", t, c.c_str());
      int x, y, w, h; double px = 0;
      if (c.rfind("pic ", 0) == 0 || c == "page 0") px = 480 * 320;
      else if (sscanf(c.c_str(), "%*s %d,%d,%d,%d", &x, &y, &w, &h) == 4) px = w * h;
      busy = slow * (.3 + px / 600);
      if (c == "page 0") reply({0x66, 0});
      if (tft != "mute") {
        if (c == "get dp") reply({0x71, 0, 0, 0, 0});
        if (c == "get scenes" && tft == "new") reply({0x71, 116, 0, 0, 0});
      } else if (c == "get scenes") reply({0x71, 116, 0, 0, 0});
    }
    busy -= 1;
    if (t % 5) continue;                                      // main loop
    if (state == "change" && t == 8000) { cur = s; dirty = true; }
    if (displayLoop()) dirty = true;
    if (dirty) { displayRender(cur, cui); dirty = false; }
    if (displayDecoTick()) dirty = true;
  }
  printf("#peak %u\n", (unsigned) peak);
}
