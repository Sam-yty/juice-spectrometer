1. Open AS7343_Lab/AS7343_Lab.ino (firmware V1.2: gain 256x, ATIME 99, ASTEP 599; the CFG reply is read back from the sensor registers) in Arduino IDE and upload to Nano 33 BLE Sense Rev2. Existing Adafruit libraries are required. Close Serial Monitor and Plotter. Firmware used for earlier data (V1.0, V1.1) is archived in firmware_archive/; see firmware_archive/README.md for which sessions used which version.
2. In a terminal in this folder: python -m pip install -r requirements.txt
3. Run python collect.py --port COM5 (replace COM5 with your actual port), or python collect.py to select a port.
4. Use d with a water cuvette and closed lid (LED off), then w with same water (LED on). Use s for each independent sample; enter juice type, sample ID and concentration in percent v/v. q exits.
5. Default 5 frames per capture (was 20 for all data up to 12-04), configurable with --frames. First three frames discarded after LED command. CSV retains all accepted raw frames, per-frame T/A and validity masks; PNG plots show mean and frame SD. Recalibrate with d then w if conditions change. Use a new sample ID for independently prepared samples, same ID for repeat readings of the same preparation.
6. Near-ceiling warning uses 95% of nominal full scale min(65535,(ATIME+1)(ASTEP+1)) = 60000 counts; verify experimentally and against hardware flags. Low signal warning uses 5 times dark SD with minimum 1 count; provisional quality criteria. NaN means invalid; negative absorbance is retained for diagnosis. Error bars show frame variability, not total uncertainty.
7. collect.py itself trains no model. Python syntax and synthetic calibration tested. Firmware V1.2 compiled with arduino-cli (arduino:mbed_nano 4.6.0) on 2026-12-04 and its serial protocol simulated against collect.py; not yet uploaded or tested on the physical Arduino by the assistant. V1.2 also prints STAT,<ms>,<STATUS2>,<ASTATUS> after each DATA line (raw saturation/gain status bytes); collect.py currently ignores these lines. Verify LED polarity and reference signals first. Keep gain/exposure fixed; if changed, update firmware and Python settings and recalibrate.
8. AUTOMATIC / BATTERY / BLUETOOTH MODE (firmware AS7343_Standalone/AS7343_Standalone.ino, V2.4, 2026-12-08).
   No buttons, no PC, nothing stored on the device. Wiring as V1.2 plus 4 x AA holder to VIN/GND. LED stays on.
   Blank, default = STORED, compiled in from model.h = dark 20261208_122809_469154:R_DARK (the 2026-12-02 dark)
   and water 20261208_122809_469154:C0001 (2026-12-08 12:29), the reference of the 12-08 training data.
   It is used after power-up and again every time a phone connects. To change the stored blank, edit
   load_training() in onboard_model.py, run python onboard_model.py, recompile and upload.
   Blank, optional = NEW: phone button "Recalibrate (water)" (or USB command CAL) with a water cuvette in and the
   lid closed: LED off -> 3 discarded + 20 dark frames, LED on -> 3 discarded + 20 water frames. Accepted only if
   the new water, read against the stored blank, is flat (range over 425-690 nm <= 0.05 A) and its mean offset is
   within +/-0.3 A, with no weak/saturated channel; otherwise "CAL REFUSED" and the previous blank stays. The new
   blank is kept in RAM until the phone reconnects, "Use stored blank" (USB: FIXED) or power-off. The calibration
   result (dark means, dark noise, water means, offset) and its 20 water frames are stored on the phone. Every
   result records which blank it used (blank=stored/new).
   Use: switch on, connect the phone page, insert a cuvette and close the lid. When the reading has changed and is
   stable again (~3 s), 20 frames are captured; LCD and phone show the result: juice type, concentration and +/-
   (leave-one-out calibration RMSE, not total uncertainty). Water gives a "WATER CHECK" with the offset against
   the blank in use (light drift); it does not change the blank. Water captures from 2026-12-02 read +0.002,
   +0.001 and -0.014 AU against the stored blank (offline check, 2026-12-07).
   LCD: absorbance bars against the blank in use (live, then the result). Footer: status | blank | phone.
   Phone: phone_app/index.html via Web Bluetooth (Android/desktop Chrome; iPhone: Bluefy browser; needs https,
   e.g. GitHub Pages). Chart 1: absorbance. Chart 2: sample S-D and blank water W-D in counts (optional log
   scale: the gap is the absorbance; dashed = stored water when a new blank is in use). Both show the last result
   or the live frame. It stores every result, its 20 raw frames and the blank in use in the phone's browser
   storage, with phone-clock times; "Results CSV" and "Raw frames CSV" export them. Results made while no phone
   is connected are only shown on the LCD and are lost.
   USB: python device_log.py --port COM5 info | selftest (on this PC: py -3.10, which has pyserial). collect.py
   still works (PC mode starts with its first LED command; if the device is capturing, collect.py may time out
   once: run it again).
   Detection and calibration thresholds are PROVISIONAL (top of the .ino): set them from a test session (empty
   holder, empty cuvette, water x3, lid open).
   V2.4 model (2026-12-08): 6 classes = juice x state (clear / turbid = freshly stirred); pineapple vs orange by
   A475/A550; LCD shows juice, concentration and state. "DILUTE x5" / "TOO DARK" = mix 1 part juice + 4 parts
   water, measure again, multiply by 5. "Too strong" = 1 + 1, multiply by 2. Training: clear apple, pineapple and
   orange from 12-04 (12-04 references), blackcurrant 12-08, stirred pineapple and orange 12-08 selected by
   data/capture_flags.csv (12-08 references). RESULT adds state=, class=, ratio=; SELFTEST prints the ratio too.
   V2.4 compiled with arduino-cli 2026-12-08 (387 kB); NOT yet flashed: run selftest (expect 12/12) after upload.
   Status: V2.2 flashed 2026-12-07, SELFTEST 8/8 PASS on the board (bit-identical to Python). V2.3 compiled with
   arduino-cli (arduino:mbed_nano 4.6.0, ArduinoBLE 2.1.0, 373 kB); phone page simulated in node with synthetic
   V2.3 data. Neither yet run on the phone.
