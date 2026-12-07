#include <Arduino.h>
#line 1 "D:\\samyty\\Cambridge\\Mres_sensor\\sensor_principle\\Coursework1\\juice_spectrometer_lab\\AS7343_Lab\\AS7343_Lab.ino"
// Nano 33 BLE Sense Rev2, Adafruit AS7343, Waveshare ST7789 240x280 LCD.
// AS7343: VIN=3V3, GND=GND, SDA=A4, SCL=A5.
// LCD: VCC=3V3, GND=GND, DIN=D11, CLK=D13, CS=D10, DC=D7, RST=D8, BL=D9.
// LED: red=3V3, black=GND, green=D3.
// Libraries: Adafruit AS7343, Adafruit ST7735 and ST7789 Library,
// Adafruit GFX Library, plus dependencies. Serial Monitor/Plotter: 115200.
// This is a raw-count display, NOT calibrated spectral power or absorbance.
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <Adafruit_AS7343.h>

const int LED_PIN = 3;
const int LED_ON_LEVEL = HIGH; // Use the same ON level as your working LED test.
bool ledOn = true;
uint32_t PLOT_MAX = 100; // Automatic scale, updated from actual readings.
uint8_t lowerScaleFrames = 0;
const int TFT_CS = 10, TFT_DC = 7, TFT_RST = 8, TFT_BL = 9;
Adafruit_ST7789 tft(TFT_CS, TFT_DC, TFT_RST);
Adafruit_AS7343 sensor;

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

#line 36 "D:\\samyty\\Cambridge\\Mres_sensor\\sensor_principle\\Coursework1\\juice_spectrometer_lab\\AS7343_Lab\\AS7343_Lab.ino"
void message(const char *text, uint16_t colour);
#line 42 "D:\\samyty\\Cambridge\\Mres_sensor\\sensor_principle\\Coursework1\\juice_spectrometer_lab\\AS7343_Lab\\AS7343_Lab.ino"
void drawAxes();
#line 63 "D:\\samyty\\Cambridge\\Mres_sensor\\sensor_principle\\Coursework1\\juice_spectrometer_lab\\AS7343_Lab\\AS7343_Lab.ino"
void setup();
#line 87 "D:\\samyty\\Cambridge\\Mres_sensor\\sensor_principle\\Coursework1\\juice_spectrometer_lab\\AS7343_Lab\\AS7343_Lab.ino"
void loop();
#line 36 "D:\\samyty\\Cambridge\\Mres_sensor\\sensor_principle\\Coursework1\\juice_spectrometer_lab\\AS7343_Lab\\AS7343_Lab.ino"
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
  tft.setCursor(14,32); tft.print("Raw counts | Gain 16x | LED ");
  tft.print(ledOn ? "ON" : "OFF");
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
      Serial.println("ERROR: AS7343 not found. Check wiring, then RESET.");
      delay(2000);
    }
  }
  bool ok=sensor.enableLED(false) && sensor.setGain(AS7343_GAIN_16X)
          && sensor.setATIME(29) && sensor.setASTEP(599);
  if(!ok) {
    message("ERROR: sensor configuration",ST77XX_RED);
    while(true) delay(1000);
  }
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
    }
  }
  uint16_t readings[18]={0};
  if(!sensor.readAllChannels(readings)) {
    message("Read failed - check connections",ST77XX_RED);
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
  Serial.print("DATA,"); Serial.print(millis()); Serial.print(','); Serial.print(ledOn ? 1 : 0);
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
  char status[43];
  snprintf(status,sizeof(status),"AUTO  Peak:%lu  Max:%lu",
           (unsigned long)peak,(unsigned long)PLOT_MAX);
  message(status,ST77XX_GREEN);
  delay(100);
}

