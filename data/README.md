# Experimental data

| Source | Contents |
| --- | --- |
| [Measurements](measurements/) | 39 AS7343 sessions grouped by date, then session ID |
| [Benchtop](benchtop/) | Reference spectra and [sample matching notes](benchtop/spec_notes.txt) |
| [Phone](phone/) | Bluetooth exports and [event notes](phone/notes.txt) |

The [training list](training_manifest.csv) identifies 57 captures and their dark and water references.
The [capture flags](capture_flags.csv) describe sample condition and exclusions.
See [validation](../results/) for the three additional captures and grouped evaluation.
Session `20261214_124634_010957` is the test set of 41 new samples. It was not used for training.

Each session contains `frames.csv`. Where metadata changed, `frames.original.csv` and `metadata_corrections.txt` preserve the original record and the reason for the change. Recorded source paths are historical. For example, session `20261204_143212_082338` is in [20261204](measurements/20261204/20261204_143212_082338/).

For a new instrument, use [fresh calibration](../hardware/#record-data-and-train-a-model) before collecting data.
