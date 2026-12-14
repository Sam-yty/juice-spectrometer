# Building and using the spectrometer

[Parts list](BOM.csv) &middot; [Printing](enclosure_v8/README_V8.md) &middot; [Assembly](enclosure_v8/render_exploded_full.png) &middot; [Wiring](../results/figures/fig_wiring.png)

Run commands from the project root. Replace `PORT` with the port selected in the Arduino IDE.
On iPhone open the app in Bluefy. On Android use Chrome.

## Use the device

1. Install the board package *Arduino Mbed OS Nano Boards* (4.6.0) and the libraries Adafruit AS7343, Adafruit
   ST7735 and ST7789, Adafruit GFX, Adafruit BusIO and ArduinoBLE.
2. Upload `firmware/AS7343_Standalone/AS7343_Standalone.ino`.
3. Optional check: `pip install -r requirements.txt`, then `python software/device_log.py --port PORT selftest` (12/12 PASS).
4. Switch on Bluetooth, open [the phone app](https://sam-yty.github.io/juice-spectrometer/phone_app/), tap **Connect**, choose **JuiceSpec** and wait for **Connected**.
   Insert the filled cuvette and close the cap. The device waits
   about 3 s for a steady signal and measures for about 12 s (20 frames).
   Results taken without a phone are shown on the LCD only and are not stored.
5. Check the result in the phone history. Save **Results CSV** and **Raw frames CSV** before clearing the browser.
   Match rows using phone time and sequence number. The counter restarts on power-up.
   On iPhone, use **Share / save** or **Copy** if the download does not open.

Solder loose Nano headers before fitting the board. Use either a Qwiic cable or soldered sensor headers.

The device uses a stored dark and water blank. A new water blank can be measured from [the phone app](https://sam-yty.github.io/juice-spectrometer/phone_app/); it is accepted
only if it is flat (range ≤ 0.05 A over 425–690 nm) and within ±0.3 A of the stored one, and it lasts until the
phone reconnects or the power is switched off.

## Record data and train a model

1. Upload `firmware/AS7343_Lab/AS7343_Lab.ino` and run `python software/collect.py --port PORT --frames 20 --fresh-calibration`.
2. Press `d` with a water cuvette in place (LED off), `w` with the same water (LED on), then `s` for each sample.
   Stir turbid juice immediately before each capture. `q` quits.
3. Copy `data/training_manifest.csv` to `my_manifest.csv` and add one row per capture (session, capture, juice, state,
   concentration, dark and water). Use at least five concentrations per class.
4. `python software/onboard_model.py --manifest my_manifest.csv` trains, prints the leave-one-out result and writes
   `trained_model/model.h`. Nothing in `firmware/AS7343_Standalone/` changes until you add `--install`.
5. Upload `AS7343_Standalone.ino` again. `git checkout firmware/AS7343_Standalone/model.h firmware/AS7343_Standalone/model.json` restores
   the published model.

A second device needs its own stored blank. To set it up, record dark and water on it and add `--blank SESSION:DARK_ID:WATER_ID`.

Without options, `software/onboard_model.py` retrains the published model and reports whether it is the same. The model ID is a
checksum of the coefficients, so another NumPy version can change it (last digits, about 1e-13) without changing any
result. `software/report_figures.py` expects the committed model, 0xEB03E674.
