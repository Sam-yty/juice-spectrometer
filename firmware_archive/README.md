# Firmware archive and provenance

Archived 2026-12-04. Files in this folder are verbatim copies; original modification
times were preserved by the copy. Do not edit them.

## Which firmware produced which data

| Version | Archived source | Settings in the source | Compiled (Arduino IDE build cache) | Data sessions |
|---|---|---|---|---|
| V1.0 | `V1_0_gain16_atime29/AS7343_Lab/AS7343_Lab.ino` (was `AS7343_Lab/AS7343_Lab.ino` until 2026-12-04) | gain 16x, ATIME 29, ASTEP 599; no `CFG` reply | 2026-11-27 12:52:54 to 12:57:32 | `20261127_130110_697602` |
| V1.1 | `V1_1_gain256_atime99/sketch_oct28ab/sketch_oct28ab.ino` (from `C:\Users\Lenovo\Desktop\sketch_oct28ab`, saved 2026-12-01 13:50:58) | gain 256x, ATIME 99, ASTEP 599; hard-coded `CFG,256,99,599` after every `ACK` | 2026-12-01 13:51:31 to 13:52:31 | `20261201_135312_766244` up to and including `20261202_123043_716219` |
| unknown | not recoverable (overwritten in the build cache) | metadata says 256x/99/599 | before 13:51 on 2026-12-01 | `20261201_134502_409323`: the `dark` capture (led=0) reads ~6800 counts and both `water` captures (led=1) read ~0, so the LED level looks inverted. Exclude this session. |

Each `build_*` folder holds the cached `.bin`, `.hex`, `build.options.json` and the
preprocessed `.ino.cpp` that the IDE actually compiled.

## Evidence for V1.1

1. **Source identity.** The cached `sketch_oct28ab.ino.cpp` matches the archived `.ino`
   line for line. The only differences are the 4 function prototypes that the IDE adds.
   Board: `arduino:mbed_nano:nano33ble`.
2. **Timing.** The cache has no compile after 2026-12-01 13:52:31 (checked 2026-12-04).
   The first valid 256x session started at 13:53:12.
3. **Reproducible binary.** On 2026-12-04 the archived source was recompiled with arduino-cli
   1.5.1, `arduino:mbed_nano` 4.6.0, Adafruit AS7343 1.1.0, BusIO 1.17.4, GFX 2.0.0 and
   ST7735/ST7789 1.12.0. The result matched the cached `.bin` byte for byte
   (SHA-256 `A00D84FF…25A5BE0AF`).
4. **Raw-count ratio.** For each channel at 425–640 nm, the water reference after 12-01
   divided by the water reference on 11-27 gives 53–56. The nominal ratio is
   16 × (100·600)/(30·600) = 53.3.

## Limits: what this does NOT prove

- The build cache shows what was **compiled**, not what was **uploaded**. Uploads are not
  logged. An upload from another route cannot be excluded: another PC, the CLI, or an
  unsaved editor buffer.
- The V1.1 `CFG` line is a hard-coded string. Receiving it shows only that `setGain`,
  `setATIME` and `setASTEP` returned success in `setup()`. It is not a register read-back.
- The raw-count ratio constrains only the product of gain and integration time
  (128x with ATIME 199 would give the same ratio). Optical set-up also differs from day
  to day by a few percent.
- Conclusion for sessions up to 2026-12-02: several independent lines of evidence agree
  with gain 256x, ATIME 99, ASTEP 599. These settings were **not confirmed by register
  read-back**.

## V1.2 (current `AS7343_Lab/AS7343_Lab.ino`)

- Measurement settings and the DATA line are identical to V1.1.
- `CFG,<gain>,<ATIME>,<ASTEP>` is built from values read back from the AS7343 registers
  (CFG1 AGAIN, ATIME, ASTEP). collect.py's exact check therefore tests the chip itself.
  If an I2C read fails, the read-back gives a value that cannot match (gain code 31,
  ATIME 255), so the capture is refused.
- After each DATA line: `STAT,<ms>,<STATUS2>,<ASTATUS>`, the raw status bytes from the same
  measurement. Datasheet meaning, still to be confirmed on hardware: STATUS2 bit4
  ASAT_DIGITAL and bit3 ASAT_ANALOG; ASTATUS bit7 ASAT_STATUS and bits 3:0 AGAIN_STATUS.
  The current collect.py ignores STAT lines; they are not yet written to the CSV.
- The LCD status line shows `SAT!` in red when a saturation bit is set.
- Compiled 2026-12-04 with the toolchain above (`.bin` SHA-256 `D4BB596F…ED5867DA`),
  and its serial protocol was simulated against collect.py. **Not yet uploaded or tested
  on hardware.**

## Checking which firmware is on the board

Close collect.py. Open the Serial Monitor at 115200 baud and press RESET on the Nano.

- V1.1 prints `AS7343_LAB_V1.1` and then `CFG,256,99,599` (hard-coded).
- V1.2 prints `AS7343_LAB_V1.2` and then the read-back `CFG,...`.
- V1.0 prints no banner.

## SHA-256

| File | SHA-256 |
|---|---|
| V1_0 `AS7343_Lab.ino` | `8FC25156DF3F7AC39D501F18E1751F4818970B04EDAAA412C8A2BE0CC367326D` |
| V1_0 `AS7343_Lab.ino.bin` | `AE0A22C221C3BE75842B38981DA1E12F2D0BBF5E7F18C2C6B3F2E20F5A2DD1A3` |
| V1_1 `sketch_oct28ab.ino` | `B78B1D2AFBDCC73E29B95A1BDCB5051A8B99FE6625ED85B70C125EC6A0719353` |
| V1_1 `sketch_oct28ab.ino.bin` | `A00D84FFC1305EC0A8FFC7ACF37FDF2569106CA19D0183F5DA8F9AF25A5BE0AF` |
| V1_2 `AS7343_Lab.ino.bin` (2026-12-04 build) | `D4BB596FE667873A912052919EA840A89211E446A6543E08855B3622ED5867DA` |

## V2.3 (clear-juice model), archived 2026-12-08

`V2_3_clear_model/`: the standalone firmware V2.3 (`AS7343_Standalone.ino`, `juice_algo.h`), its
generated model (`model.h`, `model.json`, MODEL_ID 0xD4C3805E, 4 classes trained on the 12-04 data),
the training script `onboard_model.py` and the phone app `index.html`. These were the versions in use
before the two-step (clear/turbid + 475/550 ratio) model V2.4 replaced them on 2026-12-08.
