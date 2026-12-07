// AS7343_LAB_V1.2  (based on V1.1 = firmware_archive/V1_1_gain256_atime99)
// Nano 33 BLE Sense Rev2, Adafruit AS7343, Waveshare ST7789 240x280 LCD.
// AS7343: VIN=3V3, GND=GND, SDA=A4, SCL=A5.
// LCD: VCC=3V3, GND=GND, DIN=D11, CLK=D13, CS=D10, DC=D7, RST=D8, BL=D9.
// External white LED: red=3V3, black=GND, green=D3; HIGH = ON (checked physically).
// Libraries: Adafruit AS7343 (1.1.0), Adafruit ST7735 and ST7789, Adafruit GFX, BusIO.
// LCD shows raw counts, NOT calibrated transmission or absorbance.
//
// Measurement settings are identical to V1.1: gain 256x, ATIME 99, ASTEP 599,
// 18-channel auto-SMUX, one measurement per loop, same DATA line.
// Changes from V1.1:
//  1. CFG reply is built from values READ BACK from the AS7343 registers
//     (CFG1 AGAIN, ATIME, ASTEP), not from a hard-coded string. Same format,
//     so collect.py's exact check "CFG,256,99,599" now tests the chip itself.
//  2. After every DATA line a STAT line gives the raw STATUS2 and ASTATUS bytes
//     captured during that same measurement:
//        STAT,<arduino_ms same as DATA>,<STATUS2>,<ASTATUS>
//     Datasheet meaning (to be confirmed on hardware): STATUS2 bit6 AVALID,
//     bit4 ASAT_DIGITAL, bit3 ASAT_ANALOG; ASTATUS bit7 ASAT_STATUS,
//     bits3:0 AGAIN_STATUS (gain code applied to the latched data).
//     Older collect.py ignores non-DATA lines, so this is backward compatible.
//  3. Serial error lines (ERR,...) on sensor/config/read failure.
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <Adafruit_AS7343.h>

const char FW_VERSION[] = "AS7343_LAB_V1.2";
const as7343_gain_t GAIN_SETTING = AS7343_GAIN_256X;
const uint8_t ATIME_SETTING = 99;
const uint16_t ASTEP_SETTING = 599;

// Same measurement sequence as Adafruit_AS7343::readAllChannels() in library
// v1.1.0, except that the STATUS2 byte that signalled AVALID and the ASTATUS
// byte read to latch the data are returned instead of being discarded.
class LabAS7343 : public Adafruit_AS7343 {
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
    status_reg.write(status_val); // write back to self-clear
    Adafruit_BusIO_Register astatus_reg(i2c_dev, AS7343_ASTATUS);
    astatus_reg.read();

    if (!startMeasurement()) return false;

    Adafruit_BusIO_Register status2_reg(i2c_dev, AS7343_STATUS2);
    uint32_t start = millis();
    while (true) {
      setBank(false); // as dataReady() does
      if (status2_reg.read(status2, 1) && (*status2 & 0x40)) break; // AVALID
      if (millis() - start > 1000) {
        stopMeasurement();
        return false;
      }
      delay(1);
    }

    if (!astatus_reg.read(astatus, 1)) *astatus = 0xFF; // sentinel: read failed

    Adafruit_BusIO_Register data_reg(i2c_dev, AS7343_DATA_0_L, 2);
    if (!data_reg.read((uint8_t *)buf, n * 2)) return false;

    stopMeasurement();
    return true;
  }
};

const int LED_PIN = 3;
const int LED_ON_LEVEL = HIGH;
bool ledOn = true;
uint32_t PLOT_MAX = 100; // Automatic LCD scale, updated from actual readings.
uint8_t lowerScaleFrames = 0;
char gainLabel[8] = "?";
const int TFT_CS = 10, TFT_DC = 7, TFT_RST = 8, TFT_BL = 9;
Adafruit_ST7789 tft(TFT_CS, TFT_DC, TFT_RST);
LabAS7343 sensor;

const uint8_t bands[12] = {
  AS7343_CHANNEL_F1, AS7343_CHANNEL_F2, AS7343_CHANNEL_FZ,
  AS7343_CHANNEL_F3, AS7343_CHANNEL_F4, AS7343_CHANNEL_F5,
  AS7343_CHANNEL_FY, AS7343_CHANNEL_FXL, AS7343_CHANNEL_F6,
  AS7343_CHANNEL_F7, AS7343_CHANNEL_F8, AS7343_CHANNEL_NIR
};
const uint16_t wavelengths[12] = {405,425,450,475,515,550,555,600,640,690,745,855};
// Illustrative visible-band colours; NIR bands deliberately use grey.
const uint16_t colours[12] = {
  0x801F,0x481F,0x001F,0x05FF,0x07E0,0xAFE0,
  0xFFE0,0xFD20,0xF800,0xA800,0xBDF7,0x7BEF
};
const int X0=34, Y0=52, BASE_Y=177, GRAPH_H=125, STEP=20, BAR_W=13;

void message(const char *text, uint16_t colour) {
  tft.fillRect(14,216,252,12,ST77XX_BLACK);
  tft.setTextSize(1); tft.setTextColor(colour);
  tft.setCursor(14,216); tft.print(text);
}

void drawAxes() {
  tft.fillScreen(ST77XX_BLACK);
  tft.setTextWrap(false);
  tft.setTextSize(2); tft.setTextColor(ST77XX_CYAN);
  tft.setCursor(14,10); tft.print("AS7343 SPECTRUM");
  tft.setTextSize(1); tft.setTextColor(ST77XX_WHITE);
  tft.setCursor(14,32); tft.print("Raw counts | Gain "); tft.print(gainLabel);
  tft.print("x | LED "); tft.print(ledOn ? "ON" : "OFF");
  tft.drawFastVLine(X0-3,Y0,GRAPH_H+1,ST77XX_WHITE);
  tft.drawFastHLine(X0-3,BASE_Y,243,ST77XX_WHITE);
  tft.setCursor(1,Y0);
  if(PLOT_MAX>=1000) { tft.print(PLOT_MAX/1000.0,1); tft.print('k'); }
  else tft.print(PLOT_MAX);
  tft.setCursor(20,BASE_Y-7); tft.print('0');
  for(int i=0;i<12;i++) {
    tft.setCursor(X0+i*STEP-2,186);
    tft.print(wavelengths[i]);
  }
  tft.setCursor(100,200); tft.print("Wavelength (nm)");
}

// Gain code -> multiplier text: 0 -> "0.5", n -> 2^(n-1). I2C failure gives
// code 31, which cannot match the expected 256.
void gainText(uint8_t code, char *out, size_t size) {
  if (code == AS7343_GAIN_0_5X) snprintf(out, size, "0.5");
  else if (code <= AS7343_GAIN_2048X) snprintf(out, size, "%lu", 1UL << (code - 1));
  else snprintf(out, size, "BAD%u", code);
}

// Reads the settings back from the chip and prints CFG,<gain>,<ATIME>,<ASTEP>.
void printConfigReadback() {
  char g[8];
  gainText((uint8_t)sensor.getGain(), g, sizeof(g));
  uint8_t at = sensor.getATIME();
  uint16_t as = sensor.getASTEP();
  strncpy(gainLabel, g, sizeof(gainLabel) - 1);
  Serial.print("CFG,"); Serial.print(g); Serial.print(',');
  Serial.print(at); Serial.print(','); Serial.println(as);
}

void setup() {
  digitalWrite(LED_PIN,LED_ON_LEVEL); pinMode(LED_PIN,OUTPUT);
  pinMode(TFT_BL,OUTPUT); digitalWrite(TFT_BL,HIGH);
  Serial.begin(115200);
  tft.init(240,280);
  tft.setSPISpeed(4000000);
  tft.setRotation(1); // Landscape: width=280, height=240.
  drawAxes();
  if (!sensor.begin()) {
    message("ERROR: AS7343 wiring A4/A5/3V3/GND",ST77XX_RED);
    while(true) {
      Serial.println("ERR,SENSOR_NOT_FOUND");
      delay(2000);
    }
  }
  bool ok=sensor.enableLED(false) && sensor.setGain(GAIN_SETTING)
          && sensor.setATIME(ATIME_SETTING) && sensor.setASTEP(ASTEP_SETTING);
  if(!ok) {
    message("ERROR: sensor configuration",ST77XX_RED);
    while(true) {
      Serial.println("ERR,CONFIG_WRITE");
      delay(2000);
    }
  }
  Serial.println(FW_VERSION);
  printConfigReadback();
  drawAxes(); // redraw header with the read-back gain
  message("AUTO scale - raw counts",ST77XX_GREEN);
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '0' || c == '1') {
      ledOn = (c == '1');
      digitalWrite(LED_PIN, ledOn ? LED_ON_LEVEL : !LED_ON_LEVEL);
      delay(500);
      drawAxes();
      Serial.print("ACK,"); Serial.println(ledOn ? 1 : 0);
      printConfigReadback(); // must stay directly after ACK (collect.py reads it next)
    }
  }
  uint16_t readings[18]={0};
  uint8_t status2=0, astatus=0;
  if(!sensor.readAllChannelsWithStatus(readings, &status2, &astatus)) {
    message("Read failed - check connections",ST77XX_RED);
    Serial.println("ERR,READ");
    delay(500); return;
  }
  uint32_t peak=0;
  for(int i=0;i<12;i++) if(readings[bands[i]]>peak) peak=readings[bands[i]];
  uint32_t target=(peak*120+99)/100; // Approximately 20% headroom.
  if(target<10) target=10;
  uint32_t step=1;
  while(target/step>100) step*=10;
  target=((target+step-1)/step)*step;
  bool rescale=false;
  if(peak*10>PLOT_MAX*9) { // Expand before the bars reach the top.
    PLOT_MAX=target; lowerScaleFrames=0; rescale=true;
  } else if(target*4<PLOT_MAX*3) { // Delay shrinking to avoid scale jitter.
    if(++lowerScaleFrames>=8) {
      PLOT_MAX=target; lowerScaleFrames=0; rescale=true;
    }
  } else lowerScaleFrames=0;
  if(rescale) drawAxes();
  const uint32_t ms = millis();
  Serial.print("DATA,"); Serial.print(ms); Serial.print(','); Serial.print(ledOn ? 1 : 0);
  for(int i=0;i<12;i++) {
    const uint32_t value=readings[bands[i]];
    uint32_t displayed=value;
    if(displayed>PLOT_MAX) displayed=PLOT_MAX;
    const int height=(displayed*GRAPH_H)/PLOT_MAX;
    const int x=X0+i*STEP;
    tft.fillRect(x,Y0,BAR_W,GRAPH_H,ST77XX_BLACK);
    if(height>0) tft.fillRect(x,BASE_Y-height,BAR_W,height,colours[i]);
    if(value>PLOT_MAX) tft.fillRect(x,Y0,BAR_W,3,ST77XX_RED);
    Serial.print(','); Serial.print(value);
  }
  Serial.println();
  Serial.print("STAT,"); Serial.print(ms); Serial.print(',');
  Serial.print(status2); Serial.print(','); Serial.println(astatus);
  const bool satFlag = (status2 & 0x18) || (astatus & 0x80);
  char status[43];
  snprintf(status,sizeof(status),"%s Peak:%lu Max:%lu", satFlag ? "SAT!" : "AUTO",
           (unsigned long)peak,(unsigned long)PLOT_MAX);
  message(status, satFlag ? ST77XX_RED : ST77XX_GREEN);
  delay(100);
}
