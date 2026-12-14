// AS7343_STANDALONE_V2.4 -- automatic juice analyser: no buttons, no PC, results to a phone over Bluetooth.
// Insert a cuvette and close the lid: when the reading has changed and is stable again, 20 frames are
// captured; the LCD shows the absorbance spectrum, juice type and concentration, and the result plus all
// 20 raw frames are sent over Bluetooth LE to the phone page (phone_app/index.html), which stores them.
// NOTHING IS STORED ON THE DEVICE: if no phone is connected, the result is only shown on the LCD.
//
// Blank (dark + water reference):
//  * DEFAULT = the STORED blank: the dark and water references measured with collect.py (the ones the
//    model was trained with), compiled in from model.h (FIXED_REF). It is used after power-up and again
//    EVERY TIME A PHONE CONNECTS.
//  * NEW blank on request: the phone's "Recalibrate" button (BLE command CAL, or USB command CAL) with a
//    cuvette of water in the holder and the lid closed: LED off -> 20 dark frames, LED on -> 20 water
//    frames. It is accepted only if it looks like water relative to the stored blank (flat, light level
//    within a factor ~2); it is then used until the phone reconnects, the phone's "Use stored blank"
//    button (command FIXED) is pressed, or the power is switched off. Never written to flash.
//  * Inserting water at any time shows a "WATER CHECK" with the apparent absorbance offset against the
//    blank in use; this does not change the blank.
//
// Analysis (V2.4, see juice_algo.h / onboard_model.py): class = juice + state (clear = settled/clear juice,
// turbid = freshly stirred, cloudy juice), pineapple vs orange by A(475)/A(550); then the concentration.
//
// Based on AS7343_Lab V1.2 (same sensor settings and PC protocol).
// Hardware: Nano 33 BLE Sense Rev2, Adafruit AS7343, Waveshare ST7789 240x280 LCD, white LED module.
//   AS7343: VIN=3V3, GND=GND, SDA=A4, SCL=A5.
//   LCD:    VCC=3V3, GND=GND, DIN=D11, CLK=D13, CS=D10, DC=D7, RST=D8, BL=D9.
//   LED:    red=3V3, black=GND, green=D3; HIGH = ON.
//   Battery: 4 x AA holder (6 V) to VIN and GND. No buttons.
// Modes: AUTO (default) or PC MODE (entered when collect.py sends '0'/'1'; then exactly V1.2 behaviour).
// USB text commands: INFO, SELFTEST, CAL (new blank), FIXED (back to the stored blank).
//
// PROVISIONAL thresholds (set them from a test session: empty holder, empty cuvette, water x3, lid open):
// CHANGE_FRAC, DRIFT_FRAC, STABLE_*, WATER_*, EMPTY_NEG, CAL_*.
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <Adafruit_AS7343.h>
#include <ArduinoBLE.h>
#include "juice_algo.h"

const char FW_VERSION[] = "AS7343_STANDALONE_V2.4.1";
const as7343_gain_t GAIN_SETTING = AS7343_GAIN_256X;
const uint8_t ATIME_SETTING = 99;
const uint16_t ASTEP_SETTING = 599;
const double LIMIT = 0.95 * 60000.0;   // 95 % of min(65535, (ATIME+1)(ASTEP+1))
const int N_FRAMES = 20;

// Automatic detection (provisional)
const double CHANGE_FRAC = 0.03;   // frame-to-frame change of the summed shape-channel counts
const double DRIFT_FRAC = 0.08;    // change relative to the level at the last capture
const int    STABLE_N = 5;         // frames in the stability window (~3 s)
const double STABLE_FRAC = 0.005, STABLE_ABS = 20;   // window max-min below max(frac*mean, abs counts)
const double WATER_RANGE = 0.015, WATER_MEAN = 0.05; // flat and close to the fixed blank -> water check
const double EMPTY_NEG = -0.03;    // >= 3 shape channels below this: brighter than blank (no cuvette?)
// Recalibration: the new water, read against the STORED blank, must be flat (range over the shape
// channels) and have a moderate mean offset (0.3 A = light level x0.5 to x2); otherwise it is refused.
const double CAL_RANGE = 0.05, CAL_MEAN = 0.3;
const int N_DISCARD = 3;           // frames dropped after switching the LED, as collect.py

void idleHook();

class LabAS7343 : public Adafruit_AS7343 {   // same as V1.2, plus idleHook() while waiting
public:
  bool readAllChannelsWithStatus(uint16_t *buf, uint8_t *status2, uint8_t *astatus) {
    setBank(false);
    as7343_smux_mode_t mode = getSMUXMode();
    uint8_t n = 6;
    if (mode == AS7343_SMUX_12CH) n = 12;
    else if (mode == AS7343_SMUX_18CH) n = 18;
    stopMeasurement();
    Adafruit_BusIO_Register status_reg(i2c_dev, AS7343_STATUS);
    uint8_t status_val = status_reg.read();
    status_reg.write(status_val);
    Adafruit_BusIO_Register astatus_reg(i2c_dev, AS7343_ASTATUS);
    astatus_reg.read();
    if (!startMeasurement()) return false;
    Adafruit_BusIO_Register status2_reg(i2c_dev, AS7343_STATUS2);
    uint32_t start = millis();
    while (true) {
      setBank(false);
      if (status2_reg.read(status2, 1) && (*status2 & 0x40)) break;  // AVALID
      if (millis() - start > 1000) { stopMeasurement(); return false; }
      idleHook();
      delay(1);
    }
    if (!astatus_reg.read(astatus, 1)) *astatus = 0xFF;
    Adafruit_BusIO_Register data_reg(i2c_dev, AS7343_DATA_0_L, 2);
    if (!data_reg.read((uint8_t *)buf, n * 2)) return false;
    stopMeasurement();
    return true;
  }
};

const int LED_PIN = 3, LED_ON_LEVEL = HIGH;
const int TFT_CS = 10, TFT_DC = 7, TFT_RST = 8, TFT_BL = 9;
Adafruit_ST7789 tft(TFT_CS, TFT_DC, TFT_RST);
LabAS7343 sensor;
const uint8_t bands[12] = {
  AS7343_CHANNEL_F1, AS7343_CHANNEL_F2, AS7343_CHANNEL_FZ, AS7343_CHANNEL_F3, AS7343_CHANNEL_F4, AS7343_CHANNEL_F5,
  AS7343_CHANNEL_FY, AS7343_CHANNEL_FXL, AS7343_CHANNEL_F6, AS7343_CHANNEL_F7, AS7343_CHANNEL_F8, AS7343_CHANNEL_NIR
};
const uint16_t wavelengths[12] = {405,425,450,475,515,550,555,600,640,690,745,855};
const uint16_t colours[12] = {0x801F,0x481F,0x001F,0x05FF,0x07E0,0xAFE0,0xFFE0,0xFD20,0xF800,0xA800,0xBDF7,0x7BEF};

bool ledOn = false, pcMode = false;
char gainLabel[8] = "?";
uint8_t gainCode = 0, atimeRead = 0; uint16_t astepRead = 0;
uint16_t captureNo = 0;   // captures since power-up (identifier; the phone adds the date/time)

// Blank in use: the stored one (FIXED_REF) or a new one from "Recalibrate". RAM only.
RefStats activeRef = FIXED_REF;
uint8_t refSource = 0;    // 0 = stored blank, 1 = new blank
uint8_t refSeq = 0;       // incremented whenever the blank in use changes (the phone then re-reads REF)
uint16_t refCalSeq = 0;   // capture number of the calibration that made the new blank (0 = stored)
bool calRequest = false, revertRequest = false;
const char *blankName() { return refSource ? "new" : "stored"; }

// ---------------------------------------------------------------- Bluetooth LE
// Service and characteristics (phone_app/index.html uses the same UUIDs):
//   STATUS  notify/read 8 bytes: state u8 (0 monitor, 1 capture, 2 calibrate), progress u8 (frames done;
//           out of 20, or 40 when calibrating), resultSeq u16, liveSeq u16, flags u8, refSeq u8
//           flags: bit0 = stored blank in use (0 = new blank)
//   LIVE    read 48 bytes: raw counts u16[12], live absorbance int16[12] in mAU (0x7FFF = invalid)
//   RESULT  read text <= 512 bytes "key=value;..." (latest capture or calibration)
//   FRAMES  read 482 bytes: capture number u16, then raw counts u16[20][12] of that capture
//           (for a calibration: the 20 water frames; the dark means are in RESULT)
//   REF     read 196 bytes: source u8 (0 stored, 1 new), refSeq u8, calibration capture number u16,
//           then float32[12] x 4: dark and water means in use, stored dark and water means
//   COMMAND write text: "MEASURE" (capture now), "CAL" (new blank: water in), "FIXED" (stored blank)
//   On every phone connection the device goes back to the stored blank.
#define UUID_SVC    "7e1c0001-5a3b-4c1d-9e2f-0a1b2c3d4e5f"
#define UUID_STATUS "7e1c0002-5a3b-4c1d-9e2f-0a1b2c3d4e5f"
#define UUID_LIVE   "7e1c0003-5a3b-4c1d-9e2f-0a1b2c3d4e5f"
#define UUID_RESULT "7e1c0004-5a3b-4c1d-9e2f-0a1b2c3d4e5f"
#define UUID_CMD    "7e1c0005-5a3b-4c1d-9e2f-0a1b2c3d4e5f"
#define UUID_FRAMES "7e1c0006-5a3b-4c1d-9e2f-0a1b2c3d4e5f"
#define UUID_REF    "7e1c0007-5a3b-4c1d-9e2f-0a1b2c3d4e5f"
BLEService bleSvc(UUID_SVC);
BLECharacteristic bleStatus(UUID_STATUS, BLERead | BLENotify, 8, true);
BLECharacteristic bleLive(UUID_LIVE, BLERead, 48, true);
BLECharacteristic bleResult(UUID_RESULT, BLERead, 512);
BLECharacteristic bleFrames(UUID_FRAMES, BLERead, 2 + 2 * 12 * 20, true);
BLECharacteristic bleCmd(UUID_CMD, BLEWrite | BLEWriteWithoutResponse, 20);
BLECharacteristic bleRef(UUID_REF, BLERead, 196, true);
bool bleOk = false, forceMeasure = false;
enum State { ST_MONITOR = 0, ST_CAPTURE = 1, ST_CAL = 2 };
uint8_t state = ST_MONITOR, progressFrames = 0; uint16_t resultSeqBle = 0, liveSeqBle = 0;

void idleHook() { if (bleOk) BLE.poll(); }
bool phoneConnected() { return bleOk && BLE.connected(); }

void bleSendStatus() {
  if (!bleOk) return;
  uint8_t s[8] = {state, progressFrames, (uint8_t)(resultSeqBle & 255), (uint8_t)(resultSeqBle >> 8),
                  (uint8_t)(liveSeqBle & 255), (uint8_t)(liveSeqBle >> 8), (uint8_t)(refSource == 0 ? 1 : 0), refSeq};
  bleStatus.writeValue(s, 8);
}

void bleSendRef() {
  if (!bleOk) return;
  uint8_t b[196];
  b[0] = refSource; b[1] = refSeq; b[2] = refCalSeq & 255; b[3] = refCalSeq >> 8;
  for (int i = 0; i < 12; i++) {   // little-endian float32, as the nRF52840
    float v[4] = {(float)activeRef.darkMean[i], (float)activeRef.waterMean[i], (float)FIXED_REF.darkMean[i], (float)FIXED_REF.waterMean[i]};
    for (int k = 0; k < 4; k++) memcpy(b + 4 + 48 * k + 4 * i, &v[k], 4);
  }
  bleRef.writeValue(b, sizeof(b));
}

void onBleConnected(BLEDevice central) { revertRequest = true; }   // handled in autoStep()

void bleInit() {
  if (!BLE.begin()) { bleOk = false; return; }
  BLE.setLocalName("JuiceSpec"); BLE.setDeviceName("JuiceSpec");
  BLE.setAdvertisedService(bleSvc);
  bleSvc.addCharacteristic(bleStatus); bleSvc.addCharacteristic(bleLive); bleSvc.addCharacteristic(bleResult);
  bleSvc.addCharacteristic(bleFrames); bleSvc.addCharacteristic(bleCmd); bleSvc.addCharacteristic(bleRef);
  BLE.addService(bleSvc);
  BLE.setEventHandler(BLEConnected, onBleConnected);
  const char *hello = "kind=none;fw=AS7343_STANDALONE_V2.4";
  bleResult.writeValue((const uint8_t *)hello, strlen(hello));
  bleOk = true;
  bleSendRef();
  bleSendStatus();
  BLE.advertise();
}

void blePollCommands() {
  if (!bleOk) return;
  BLE.poll();
  if (bleCmd.written()) {
    char c[21] = {0}; int n = bleCmd.valueLength(); if (n > 20) n = 20;
    bleCmd.readValue((uint8_t *)c, n);
    if (!strncmp(c, "MEASURE", 7)) forceMeasure = true;
    else if (!strncmp(c, "CAL", 3)) calRequest = true;
    else if (!strncmp(c, "FIXED", 5)) revertRequest = true;
  }
}

// ---------------------------------------------------------------- display
void drawText(int x, int y, uint8_t size, uint16_t col, const char *s) {
  tft.setTextSize(size); tft.setTextColor(col); tft.setCursor(x, y); tft.print(s);
}

void message(const char *title, uint16_t titleCol, const char *l1, const char *l2 = "", const char *l3 = "") {
  tft.fillScreen(ST77XX_BLACK);
  drawText(10, 12, 3, titleCol, title);
  drawText(10, 70, 2, ST77XX_WHITE, l1); drawText(10, 100, 2, ST77XX_WHITE, l2); drawText(10, 130, 2, ST77XX_WHITE, l3);
}

// Header: rows 0-87. Chart: rows 88-221. Footer: rows 222-239.
const int CH_X0 = 34, CH_Y0 = 96, CH_BASE = 196, CH_H = 100, CH_STEP = 20, CH_W = 13;

void clearHeader() { tft.fillRect(0, 0, 280, 88, ST77XX_BLACK); }

// One line of size-1 text (46 characters fit): status | blank in use | phone.
void footer(const char *s, uint16_t col) {
  tft.fillRect(0, 222, 280, 18, ST77XX_BLACK);
  char b[64];
  snprintf(b, sizeof(b), "%s | %s | %s", s, refSource ? "NEW blank" : "stored blank",
           !bleOk ? "BLE off" : (BLE.connected() ? "phone ok" : "no phone"));
  drawText(4, 228, 1, col, b);
}

// Absorbance bars at the measured channels; white square = measured value; red x = invalid channel.
void drawChart(const double *v, uint16_t valid) {
  static double top = 0.5; static bool first = true;
  double mx = 0;
  for (int i = 0; i < 12; i++) if (((valid >> i) & 1) && v[i] > mx) mx = v[i];
  double want = mx < 0.2 ? 0.2 : ceil(mx * 1.2 * 10) / 10;
  if (first || want > top || want < top * 0.6) {
    top = want; first = false;
    tft.fillRect(0, 88, 280, 134, ST77XX_BLACK);
    tft.drawFastVLine(CH_X0 - 3, CH_Y0, CH_H + 1, ST77XX_WHITE); tft.drawFastHLine(CH_X0 - 3, CH_BASE, 243, ST77XX_WHITE);
    char s[16]; snprintf(s, sizeof(s), "%.1f", top);
    drawText(2, CH_Y0, 1, ST77XX_WHITE, s); drawText(2, CH_BASE - 8, 1, ST77XX_WHITE, "0");
    drawText(2, CH_Y0 + 12, 1, 0x8410, "A");
    for (int i = 0; i < 12; i++) {
      tft.setTextSize(1); tft.setTextColor(0xBDF7); tft.setCursor(CH_X0 + i * CH_STEP - 2, CH_BASE + 4);
      tft.print(wavelengths[i]);
    }
  }
  for (int i = 0; i < 12; i++) {
    int x = CH_X0 + i * CH_STEP;
    tft.fillRect(x, CH_Y0, CH_W, CH_H, ST77XX_BLACK);
    if (!((valid >> i) & 1)) { drawText(x + 3, CH_BASE - 10, 1, ST77XX_RED, "x"); continue; }
    double f = v[i] / top; if (f > 1) f = 1;
    int h = f > 0 ? (int)(f * CH_H) : 0;
    if (h > 0) tft.fillRect(x, CH_BASE - h, CH_W, h, colours[i]);
    tft.fillRect(x + 4, CH_BASE - h - 2, 5, 5, ST77XX_WHITE);
    if (v[i] / top > 1) tft.fillRect(x, CH_Y0, CH_W, 3, ST77XX_RED);
  }
}

// ---------------------------------------------------------------- sensor helpers
void gainText(uint8_t code, char *out, size_t size) {
  if (code == AS7343_GAIN_0_5X) snprintf(out, size, "0.5");
  else if (code <= AS7343_GAIN_2048X) snprintf(out, size, "%lu", 1UL << (code - 1));
  else snprintf(out, size, "BAD%u", code);
}

void printConfigReadback() {
  gainCode = (uint8_t)sensor.getGain(); atimeRead = sensor.getATIME(); astepRead = sensor.getASTEP();
  char g[8]; gainText(gainCode, g, sizeof(g));
  strncpy(gainLabel, g, sizeof(gainLabel) - 1);
  if (Serial) { Serial.print("CFG,"); Serial.print(g); Serial.print(','); Serial.print(atimeRead); Serial.print(','); Serial.println(astepRead); }
}

void setLed(bool on) { ledOn = on; digitalWrite(LED_PIN, on ? LED_ON_LEVEL : !LED_ON_LEVEL); }

void streamFrame(uint32_t ms, const uint16_t *readings, uint8_t s2, uint8_t as) {
  if (!Serial) return;   // never block on USB when running from the battery
  Serial.print("DATA,"); Serial.print(ms); Serial.print(','); Serial.print(ledOn ? 1 : 0);
  for (int i = 0; i < 12; i++) { Serial.print(','); Serial.print(readings[bands[i]]); }
  Serial.println();
  Serial.print("STAT,"); Serial.print(ms); Serial.print(','); Serial.print(s2); Serial.print(','); Serial.println(as);
}

bool readFrame(uint16_t out[12], uint8_t &s2, uint8_t &as) {
  uint16_t r[18] = {0};
  if (!sensor.readAllChannelsWithStatus(r, &s2, &as)) { if (Serial) Serial.println("ERR,READ"); return false; }
  streamFrame(millis(), r, s2, as);
  for (int i = 0; i < 12; i++) out[i] = r[bands[i]];
  return true;
}

uint16_t sampleF[N_FRAMES][12];
uint8_t sampleS2[N_FRAMES], sampleAs[N_FRAMES];
uint16_t darkF[N_FRAMES][12];
uint8_t darkS2[N_FRAMES], darkAs[N_FRAMES];

// N_FRAMES frames with the LED already steady (100 ms between frames, as V1.2).
// Progress shown as (base + frames done) out of total.
bool captureFrames(uint16_t (*buf)[12], uint8_t *s2, uint8_t *as, int base, int total) {
  int got = 0; uint32_t start = millis();
  while (got < N_FRAMES) {
    if (millis() - start > 45000) return false;
    blePollCommands();
    if (!readFrame(buf[got], s2[got], as[got])) { delay(500); continue; }
    got++; progressFrames = base + got;
    tft.fillRect(0, 222, (280 * (base + got)) / total, 3, ST77XX_CYAN);
    bleSendStatus();
    delay(100);
  }
  return true;
}

bool capture() { bool ok = captureFrames(sampleF, sampleS2, sampleAs, 0, N_FRAMES); progressFrames = 0; return ok; }

// Saturation. The sensor's status flags (STATUS2 ASAT, ASTATUS bit 7) cover all 18 channels, including the
// broadband clear (VIS) channels that are not used; on water the clear channels saturate while the 12 bands
// stay far below full scale (max ~8.6k of 60k counts), so the flags set on every water (calibration refused
// 2026-12-10). "sat" therefore means: one of the 12 bands reached LIMIT in some frame; "asat" is the raw flag.
bool bandsSaturated(uint16_t (*f)[12]) {
  for (int k = 0; k < N_FRAMES; k++) for (int i = 0; i < 12; i++) if (f[k][i] >= LIMIT) return true;
  return false;
}
bool statusFlagSet(const uint8_t *s2, const uint8_t *as) {
  for (int k = 0; k < N_FRAMES; k++) if ((s2[k] & 0x18) || (as[k] & 0x80)) return true;
  return false;
}

void discardFrames(int n) {   // after switching the LED
  uint16_t f[12]; uint8_t s2, as;
  for (int k = 0; k < n; k++) { blePollCommands(); readFrame(f, s2, as); }
}

// ---------------------------------------------------------------- results
void appendList(char *b, size_t n, const char *key, const double *v, int dp = 4) {
  size_t k = strlen(b);
  if (k >= n) return;
  k += snprintf(b + k, n - k, ";%s=", key);
  for (int i = 0; i < 12 && k < n; i++) k += snprintf(b + k, n - k, i ? ",%.*f" : "%.*f", dp, v[i]);
}

void publish(const char *text) {
  captureNo++;
  if (bleOk) {
    static uint8_t fr[2 + 2 * 12 * N_FRAMES];
    fr[0] = captureNo & 255; fr[1] = captureNo >> 8;
    for (int f = 0; f < N_FRAMES; f++) for (int i = 0; i < 12; i++) {
      uint16_t v = sampleF[f][i]; fr[2 + 2 * (f * 12 + i)] = v & 255; fr[3 + 2 * (f * 12 + i)] = v >> 8;
    }
    bleFrames.writeValue(fr, sizeof(fr));
    bleResult.writeValue((const uint8_t *)text, strlen(text));
  }
  resultSeqBle++;
  if (Serial) { Serial.print("RESULT,"); Serial.println(text); }
}

void analyseCapture() {
  double A[N_CH], sdA[N_CH];
  uint16_t good = juiceAbsorbance(sampleF, N_FRAMES, activeRef, LIMIT, A);
  for (int i = 0; i < N_CH; i++) {   // frame-to-frame SD of A (ddof=1), as the PC analysis
    sdA[i] = NAN;
    if (!((good >> i) & 1)) continue;
    double ref = activeRef.waterMean[i] - activeRef.darkMean[i], s = 0, ss = 0;
    for (int f = 0; f < N_FRAMES; f++) { double a = -log10((sampleF[f][i] - activeRef.darkMean[i]) / ref); s += a; ss += a * a; }
    double m = s / N_FRAMES, var = (ss - N_FRAMES * m * m) / (N_FRAMES - 1);
    sdA[i] = sqrt(var > 0 ? var : 0);
  }
  bool sat = bandsSaturated(sampleF), asat = statusFlagSet(sampleS2, sampleAs);
  int nGood = 0, neg = 0; double lo = 1e9, hi = -1e9, sum = 0;
  for (int j = 0; j < N_SHAPE; j++) {
    double a = A[SHAPE_IDX[j]];
    if (!finiteD(a)) continue;
    nGood++; sum += a; if (a < lo) lo = a; if (a > hi) hi = a; if (a < EMPTY_NEG) neg++;
  }
  static char b[512];
  const char *stored = phoneConnected() ? "" : "NOT STORED: phone not connected";
  clearHeader();
  if (nGood == N_SHAPE && hi - lo <= WATER_RANGE && fabs(sum / nGood) <= WATER_MEAN) {
    // Water: report the offset against the fixed blank (light-level drift), do not change the blank.
    char s[48];
    drawText(8, 4, 3, ST77XX_CYAN, "WATER CHECK");
    snprintf(s, sizeof(s), "offset %+.3f A (%.1f %% light)", sum / nGood, 100.0 * pow(10, -sum / nGood));
    drawText(8, 40, 2, ST77XX_WHITE, s);
    drawText(8, 64, 1, ST77XX_WHITE, refSource ? "Against the NEW blank; blank unchanged." : "Against the stored blank; blank unchanged.");
    drawText(8, 76, 1, ST77XX_RED, stored);
    snprintf(b, sizeof(b), "kind=water_check;seq=%u;blank=%s;offset=%.4f;range=%.4f;sat=%d;asat=%d;model=%08lX",
             captureNo + 1, blankName(), sum / nGood, hi - lo, sat, asat, (unsigned long)MODEL_ID);
  } else if (neg >= 3) {
    drawText(8, 4, 3, ST77XX_YELLOW, "NO SAMPLE?");
    drawText(8, 40, 1, ST77XX_WHITE, "Brighter than the blank: cuvette missing or lid open.");
    snprintf(b, sizeof(b), "kind=empty;seq=%u;blank=%s;neg_channels=%d;model=%08lX", captureNo + 1, blankName(), neg,
             (unsigned long)MODEL_ID);
  } else {
    JuiceResult res; juicePredict(A, res);
    char s[64];
    const char *stateTxt = res.state == 1 ? "turbid (stirred)" : "clear";
    if (res.typeStatus == TYPE_OK) {
      drawText(8, 4, 3, ST77XX_GREEN, JUICE_NAMES[res.juice]);
      double rmse = CONC_LOO_RMSE[res.cls]; int dp = rmse < 1 ? 1 : 0;
      switch (res.concStatus) {
        case CONC_OK: snprintf(s, sizeof(s), "%.*f %%", dp, res.conc); drawText(8, 34, 3, ST77XX_WHITE, s);
          snprintf(s, sizeof(s), "%s  +/- %.*f  match %.1f deg", stateTxt, dp, rmse, res.angle); break;
        case CONC_ABOVE_RANGE: snprintf(s, sizeof(s), "> %.0f %%", CONC_MAX[res.cls]); drawText(8, 34, 3, ST77XX_YELLOW, s);
          snprintf(s, sizeof(s), "%s  above calibrated range", stateTxt); break;
        case CONC_BELOW_RANGE: snprintf(s, sizeof(s), "< %.0f %%", CONC_MIN[res.cls]); drawText(8, 34, 3, ST77XX_YELLOW, s);
          snprintf(s, sizeof(s), "%s  below calibrated range", stateTxt); break;
        case CONC_TOO_CONCENTRATED: drawText(8, 34, 2, ST77XX_YELLOW, "Too strong");
          snprintf(s, sizeof(s), "1 juice + 1 water, result x2 (%s)", res.state == 1 ? "turbid" : "clear"); break;
        default: drawText(8, 34, 2, ST77XX_YELLOW, "Concentration n/a"); snprintf(s, sizeof(s), "%s", stateTxt);
      }
      drawText(8, 62, 1, 0xBDF7, s);
    } else if (res.typeStatus == TYPE_AMBIGUOUS) {
      drawText(8, 4, 3, ST77XX_YELLOW, "DILUTE x5");
      drawText(8, 34, 2, ST77XX_WHITE, "1 juice + 4 water");
      snprintf(s, sizeof(s), "Pineapple/orange? 475 nm too dark");
      drawText(8, 54, 1, 0xBDF7, s);
      drawText(8, 64, 1, 0xBDF7, "Measure again, multiply result by 5.");
    } else if (res.typeStatus == TYPE_NOT_RECOGNISED) {
      drawText(8, 4, 3, ST77XX_RED, "NOT KNOWN");
      snprintf(s, sizeof(s), "closest %s (%.1f deg > %.1f)", CLASS_NAMES[res.cls], res.angle, ANGLE_REJECT_DEG);
      drawText(8, 40, 1, ST77XX_WHITE, "Not a juice in the library."); drawText(8, 54, 1, 0xBDF7, s);
    } else if (res.typeStatus == TYPE_TOO_WEAK) {
      drawText(8, 4, 3, ST77XX_YELLOW, "TOO WEAK");
      drawText(8, 40, 1, ST77XX_WHITE, "Very dilute juice, or water with light drift.");
    } else {
      drawText(8, 4, 3, ST77XX_YELLOW, "TOO DARK");
      drawText(8, 34, 2, ST77XX_WHITE, "1 juice + 4 water");
      drawText(8, 54, 1, 0xBDF7, "Measure again, multiply result by 5.");
    }
    snprintf(s, sizeof(s), "%s%s", sat ? "SATURATION FLAG " : "", stored);
    drawText(8, 76, 1, ST77XX_RED, s);
    static const char *TS[] = {"OK", "NOT_RECOGNISED", "TOO_WEAK", "TOO_DARK", "AMBIGUOUS"};
    static const char *CS[] = {"OK", "ABOVE_RANGE", "BELOW_RANGE", "TOO_CONCENTRATED", "NA"};
    snprintf(b, sizeof(b), "kind=sample;seq=%u;blank=%s;type=%s;juice=%s;state=%s;class=%s;ratio=%.3f;angle=%.2f;second=%s;"
             "angle2=%.2f;limit=%.2f;conc_status=%s;conc=%.2f;rmse=%.2f;spread=%.2f;unit=%%;sat=%d;asat=%d;model=%08lX",
             captureNo + 1, blankName(), TS[res.typeStatus], res.juice >= 0 ? JUICE_NAMES[res.juice] : "-",
             res.state >= 0 ? STATE_NAMES[res.state] : "-", res.cls >= 0 ? CLASS_NAMES[res.cls] : "-", res.ratio, res.angle,
             res.second >= 0 ? CLASS_NAMES[res.second] : "-", res.angle2, ANGLE_REJECT_DEG,
             CS[res.concStatus], res.conc, res.cls >= 0 ? CONC_LOO_RMSE[res.cls] : NAN, res.spread, sat, asat,
             (unsigned long)MODEL_ID);
  }
  appendList(b, sizeof(b), "A", A);
  appendList(b, sizeof(b), "sdA", sdA);
  publish(b);
}

// ---------------------------------------------------------------- automatic loop
double levelHist[STABLE_N]; int levelN = 0; double lastFrameLevel = -1, captureLevel = -1;
bool changed = true;
int footerKey = -1;   // what the footer shows now (-1 = redraw)

double shapeLevel(const uint16_t f[12]) { double s = 0; for (int j = 0; j < N_SHAPE; j++) s += f[SHAPE_IDX[j]]; return s; }

// After a capture or calibration of what is in the holder now: wait for the next change.
void rearm() {
  double s = 0; for (int k = 0; k < N_FRAMES; k++) s += shapeLevel(sampleF[k]);
  captureLevel = s / N_FRAMES; changed = false; levelN = 0; footerKey = -1;
}

void useStoredRef() {
  activeRef = FIXED_REF; refSource = 0; refCalSeq = 0; refSeq++;
  bleSendRef(); bleSendStatus(); footerKey = -1;
}

// New blank from the cuvette in the holder (must be water): LED off -> dark frames, LED on -> water frames.
void calibrate() {
  state = ST_CAL; progressFrames = 0; bleSendStatus();
  clearHeader();
  drawText(8, 4, 3, ST77XX_CYAN, "CALIBRATING");
  drawText(8, 40, 2, ST77XX_WHITE, "Water in, lid closed");
  drawText(8, 64, 1, 0xBDF7, "LED off: dark, then LED on: water");
  footer("calibrating: dark", ST77XX_CYAN);
  setLed(false); delay(500); discardFrames(N_DISCARD);
  bool ok = captureFrames(darkF, darkS2, darkAs, 0, 2 * N_FRAMES);
  setLed(true); delay(500);
  if (ok) {
    footer("calibrating: water", ST77XX_CYAN);
    discardFrames(N_DISCARD);
    ok = captureFrames(sampleF, sampleS2, sampleAs, N_FRAMES, 2 * N_FRAMES);
  }
  progressFrames = 0;
  if (!ok) {
    clearHeader(); drawText(8, 4, 3, ST77XX_RED, "CAL FAILED"); drawText(8, 40, 2, ST77XX_WHITE, "Sensor read error");
    state = ST_MONITOR; bleSendStatus(); footerKey = -1; return;
  }
  RefStats r; juiceRefStats(darkF, N_FRAMES, sampleF, N_FRAMES, r);
  bool sat = bandsSaturated(sampleF) || bandsSaturated(darkF);
  bool asat = statusFlagSet(sampleS2, sampleAs) || statusFlagSet(darkS2, darkAs);   // reported only
  double A[N_CH];   // the new water against the STORED blank
  uint16_t valid = juiceAbsorbance(sampleF, N_FRAMES, FIXED_REF, LIMIT, A);
  const char *why = "";
  int nGood = 0; double lo = 1e9, hi = -1e9, sum = 0;
  for (int j = 0; j < N_SHAPE; j++) {
    int ch = SHAPE_IDX[j];
    if (!(r.waterMean[ch] - r.darkMean[ch] > 5 * r.darkNoise[ch] && r.waterMax[ch] < LIMIT && r.darkMax[ch] < LIMIT))
      why = "channel too weak or saturated";
    if (finiteD(A[ch])) { nGood++; sum += A[ch]; if (A[ch] < lo) lo = A[ch]; if (A[ch] > hi) hi = A[ch]; }
  }
  double mean = nGood ? sum / nGood : NAN, range = nGood ? hi - lo : NAN;
  if (!*why && sat) why = "band channel saturated";
  if (!*why && nGood < N_SHAPE) why = "not comparable with stored blank";
  if (!*why && range > CAL_RANGE) why = "not flat: is it water?";
  if (!*why && fabs(mean) > CAL_MEAN) why = "light level far from stored blank";
  ok = !*why;
  uint16_t seq = captureNo + 1;
  if (ok) { activeRef = r; refSource = 1; refCalSeq = seq; refSeq++; }
  clearHeader();
  char s[48];
  if (ok) {
    drawText(8, 4, 3, ST77XX_GREEN, "CALIBRATED");
    snprintf(s, sizeof(s), "vs stored: %+.3f A (%.0f %% light)", mean, 100.0 * pow(10, -mean));
    drawText(8, 40, 1, ST77XX_WHITE, s);
    drawText(8, 54, 1, ST77XX_WHITE, "New blank in use until the phone");
    drawText(8, 66, 1, ST77XX_WHITE, "reconnects or the power is switched off.");
  } else {
    drawText(8, 4, 3, ST77XX_RED, "CAL REFUSED");
    drawText(8, 40, 1, ST77XX_WHITE, why);
    snprintf(s, sizeof(s), "Still using the %s blank.", blankName());
    drawText(8, 54, 1, ST77XX_WHITE, s);
  }
  drawChart(A, valid);
  static char b[512];
  snprintf(b, sizeof(b), "kind=calibration;seq=%u;status=%s;reason=%s;blank=%s;offset=%.4f;range=%.4f;sat=%d;asat=%d;model=%08lX",
           seq, ok ? "OK" : "REFUSED", ok ? "-" : why, blankName(), mean, range, sat, asat, (unsigned long)MODEL_ID);
  appendList(b, sizeof(b), "A", A);
  appendList(b, sizeof(b), "dark", r.darkMean, 1);
  appendList(b, sizeof(b), "dnoise", r.darkNoise, 1);
  appendList(b, sizeof(b), "water", r.waterMean, 1);
  publish(b);          // sends the 20 water frames
  if (ok) bleSendRef();
  rearm();             // the water now in the holder is not measured again as a sample
  state = ST_MONITOR; bleSendStatus();
}

void autoStep() {
  if (revertRequest) { revertRequest = false; useStoredRef(); }
  if (calRequest) { calRequest = false; forceMeasure = false; calibrate(); return; }
  uint16_t f[12]; uint8_t s2, as;
  if (!ledOn) setLed(true);
  if (!readFrame(f, s2, as)) { delay(500); return; }
  double L = shapeLevel(f);
  // live view + BLE live characteristic (single-frame absorbance against the blank in use)
  double A[N_CH]; uint16_t valid = 0; int16_t mA[12];
  for (int i = 0; i < 12; i++) {
    A[i] = NAN; mA[i] = 0x7FFF;
    double ref = activeRef.waterMean[i] - activeRef.darkMean[i], sig = f[i] - activeRef.darkMean[i], nz = activeRef.darkNoise[i];
    if (ref > 5 * nz && sig > 5 * nz && f[i] < LIMIT) { A[i] = -log10(sig / ref); valid |= 1u << i; mA[i] = (int16_t)lround(A[i] * 1000); }
  }
  drawChart(A, valid);
  if (bleOk) {
    uint8_t live[48];
    for (int i = 0; i < 12; i++) { live[2*i] = f[i] & 255; live[2*i+1] = f[i] >> 8; live[24+2*i] = mA[i] & 255; live[25+2*i] = (uint16_t)mA[i] >> 8; }
    bleLive.writeValue(live, 48); liveSeqBle++; bleSendStatus();
  }
  // change / stability detection
  if (lastFrameLevel > 0 && fabs(L - lastFrameLevel) > CHANGE_FRAC * lastFrameLevel) { changed = true; levelN = 0; }
  if (captureLevel > 0 && fabs(L - captureLevel) > DRIFT_FRAC * captureLevel) changed = true;
  lastFrameLevel = L;
  for (int k = STABLE_N - 1; k > 0; k--) levelHist[k] = levelHist[k - 1];
  levelHist[0] = L; if (levelN < STABLE_N) levelN++;
  bool stable = false;
  if (levelN == STABLE_N) {
    double lo = levelHist[0], hi = levelHist[0], s = 0;
    for (int k = 0; k < STABLE_N; k++) { s += levelHist[k]; if (levelHist[k] < lo) lo = levelHist[k]; if (levelHist[k] > hi) hi = levelHist[k]; }
    double tol = STABLE_FRAC * s / STABLE_N; if (tol < STABLE_ABS) tol = STABLE_ABS;
    stable = hi - lo < tol;
  }
  bool go = forceMeasure || (changed && stable);
  if (!go) {
    int key = (changed ? 1 : 0) | (phoneConnected() ? 2 : 0) | (refSource ? 4 : 0);
    if (key != footerKey) {
      footer(changed ? "waiting for stable" : "ready: insert sample", changed ? ST77XX_YELLOW : ST77XX_GREEN);
      footerKey = key;
    }
    return;
  }
  forceMeasure = false;
  state = ST_CAPTURE; bleSendStatus(); footer("capturing 20 frames", ST77XX_CYAN);
  if (!capture()) { state = ST_MONITOR; bleSendStatus(); footer("sensor error", ST77XX_RED); return; }
  rearm();
  analyseCapture();
  state = ST_MONITOR; bleSendStatus();
}

// ---------------------------------------------------------------- USB serial
void runCommand(const char *c) {
  if (!strcmp(c, "INFO")) {
    Serial.print("INFO,"); Serial.print(FW_VERSION); Serial.print(",model=0x"); Serial.print(MODEL_ID, HEX);
    Serial.print(",blank="); Serial.print(blankName()); Serial.print(",captures="); Serial.print(captureNo);
    Serial.print(",ble="); Serial.print(bleOk ? (BLE.connected() ? "connected" : "advertising") : "off");
    Serial.print(",pc_mode="); Serial.println(pcMode ? 1 : 0);
  } else if (!strcmp(c, "SELFTEST")) {
    int pass = 0; JuiceResult r;
    for (int t = 0; t < N_SELFTEST; t++) {
      bool ok = juiceSelfTestOne(t, r); pass += ok;
      Serial.print("SELFTEST,"); Serial.print(SELFTEST[t].name); Serial.print(ok ? ",PASS," : ",FAIL,");
      Serial.print(r.typeStatus); Serial.print(','); Serial.print(r.cls); Serial.print(','); Serial.print(r.angle, 6);
      Serial.print(','); Serial.print(r.ratio, 6);
      Serial.print(','); Serial.print(r.concStatus); Serial.print(','); Serial.println(r.conc, 6);
    }
    Serial.print("SELFTEST_END,"); Serial.print(pass); Serial.print(','); Serial.println(N_SELFTEST);
  } else if (!strcmp(c, "CAL")) {          // same as the phone's Recalibrate (water in the holder)
    calRequest = true; Serial.println("OK,CAL_QUEUED");
  } else if (!strcmp(c, "FIXED")) {
    revertRequest = true; Serial.println("OK,STORED_BLANK");
  } else {
    Serial.print("ERR,UNKNOWN_COMMAND,"); Serial.println(c);
  }
}

char cmdBuf[24]; uint8_t cmdLen = 0;
uint32_t plotMax = 100; uint8_t lowerScaleFrames = 0;

void drawAxesPc(uint32_t pm) {  // PC mode raw chart, as V1.2
  tft.fillScreen(ST77XX_BLACK); tft.setTextWrap(false);
  drawText(14, 10, 2, ST77XX_CYAN, "AS7343 PC MODE");
  tft.setTextSize(1); tft.setTextColor(ST77XX_WHITE); tft.setCursor(14, 32);
  tft.print("Raw counts | Gain "); tft.print(gainLabel); tft.print("x | LED "); tft.print(ledOn ? "ON" : "OFF");
  tft.drawFastVLine(31, 52, 126, ST77XX_WHITE); tft.drawFastHLine(31, 177, 243, ST77XX_WHITE);
  tft.setCursor(1, 52);
  if (pm >= 1000) { tft.print(pm / 1000.0, 1); tft.print('k'); } else tft.print(pm);
  tft.setCursor(20, 170); tft.print('0');
  for (int i = 0; i < 12; i++) { tft.setCursor(34 + i * 20 - 2, 186); tft.print(wavelengths[i]); }
  tft.setCursor(100, 200); tft.print("Wavelength (nm)");
}

void pollSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if ((c == '0' || c == '1') && cmdLen == 0) {     // PC (collect.py) LED command, as V1.2
      if (!pcMode) { pcMode = true; plotMax = 100; }
      setLed(c == '1'); delay(500);
      drawAxesPc(plotMax);
      Serial.print("ACK,"); Serial.println(ledOn ? 1 : 0);
      printConfigReadback();                         // must stay directly after ACK
      continue;
    }
    if (c == '\n' || c == '\r') { if (cmdLen) { cmdBuf[cmdLen] = 0; runCommand(cmdBuf); cmdLen = 0; } continue; }
    if (cmdLen < sizeof(cmdBuf) - 1) cmdBuf[cmdLen++] = toupper(c);
  }
}

void pcStep() {  // one V1.2 loop iteration
  uint16_t readings[18] = {0}; uint8_t s2 = 0, as = 0;
  if (!sensor.readAllChannelsWithStatus(readings, &s2, &as)) { if (Serial) Serial.println("ERR,READ"); delay(500); return; }
  uint32_t peak = 0;
  for (int i = 0; i < 12; i++) if (readings[bands[i]] > peak) peak = readings[bands[i]];
  uint32_t target = (peak * 120 + 99) / 100; if (target < 10) target = 10;
  uint32_t step = 1; while (target / step > 100) step *= 10;
  target = ((target + step - 1) / step) * step;
  bool rescale = false;
  if (peak * 10 > plotMax * 9) { plotMax = target; lowerScaleFrames = 0; rescale = true; }
  else if (target * 4 < plotMax * 3) { if (++lowerScaleFrames >= 8) { plotMax = target; lowerScaleFrames = 0; rescale = true; } }
  else lowerScaleFrames = 0;
  if (rescale) drawAxesPc(plotMax);
  streamFrame(millis(), readings, s2, as);
  for (int i = 0; i < 12; i++) {
    uint32_t v = readings[bands[i]], shown = v > plotMax ? plotMax : v;
    int h = (shown * 125) / plotMax, x = 34 + i * 20;
    tft.fillRect(x, 52, 13, 125, ST77XX_BLACK);
    if (h > 0) tft.fillRect(x, 177 - h, 13, h, colours[i]);
    if (v > plotMax) tft.fillRect(x, 52, 13, 3, ST77XX_RED);
  }
  delay(100);
}

void setup() {
  digitalWrite(LED_PIN, !LED_ON_LEVEL); pinMode(LED_PIN, OUTPUT);
  pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH);
  Serial.begin(115200);
  tft.init(240, 280); tft.setSPISpeed(4000000); tft.setRotation(1); tft.setTextWrap(false);
  if (!sensor.begin()) {
    message("SENSOR ERROR", ST77XX_RED, "AS7343 not found.", "Check A4/A5/3V3/GND.");
    while (true) { if (Serial) Serial.println("ERR,SENSOR_NOT_FOUND"); delay(2000); }
  }
  if (!(sensor.enableLED(false) && sensor.setGain(GAIN_SETTING) && sensor.setATIME(ATIME_SETTING) && sensor.setASTEP(ASTEP_SETTING))) {
    message("SENSOR ERROR", ST77XX_RED, "Configuration failed.");
    while (true) { if (Serial) Serial.println("ERR,CONFIG_WRITE"); delay(2000); }
  }
  if (Serial) Serial.println(FW_VERSION);
  printConfigReadback();
  bleInit();
  tft.fillScreen(ST77XX_BLACK);
  drawText(10, 10, 3, ST77XX_CYAN, "JUICE ANALYSER");
  drawText(10, 44, 2, ST77XX_WHITE, "Connect the phone,");
  drawText(10, 64, 2, ST77XX_WHITE, "insert a sample.");
  setLed(true);
  footer("starting", ST77XX_CYAN);
}

void loop() {
  pollSerial();
  blePollCommands();
  if (pcMode) { pcStep(); return; }
  autoStep();
  delay(100);
}
