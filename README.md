# Juice spectrometer

This portable spectrometer identifies apple, blackcurrant, orange and pineapple juice and estimates the percentage of stock juice in water.

**[Open the phone app](https://sam-yty.github.io/juice-spectrometer/phone_app/)** &middot; [Build and calibrate](hardware/) &middot; [Reproduce the results](results/)

| Task | Files |
| --- | --- |
| Build | [Parts](hardware/BOM.csv) &middot; [Enclosure](hardware/enclosure_v8/) &middot; [Wiring](results/figures/fig_wiring.png) |
| Run | [Standalone firmware](firmware/AS7343_Standalone/) &middot; [Phone app source](phone_app/) |
| Train | [Lab firmware](firmware/AS7343_Lab/) &middot; [Software](software/) &middot; [Measurements](data/) |
| Check | [Validation](results/capture_analysis/) &middot; [Test on new samples](results/independent_test/) &middot; [Figures](results/figures/) &middot; [Tests](software/tests/) |

The battery-powered instrument displays results without a computer. The optional Bluetooth app records and exports readings.

On 30 new preparations (orange and pineapple stirred) the fixed model identified juice and state in **28**, with a concentration RMSE of **5.0 percentage points** over those 28. The other two gave no result. Grouped cross-validation gave the same accuracy (56 of 60 captures) with an RMSE of 3.5 points.

Stir cloudy juice immediately before measuring. All 11 additional settled readings were correctly identified by juice but misclassified as turbid. Stirring reduced mean absolute error from 21.5 to 2.7 percentage points across the ten complete pairs.

[Software (MIT)](LICENSE) &middot; [Hardware (CERN-OHL-P-2.0)](hardware/LICENSE) &middot; [Data (CC BY 4.0)](data/LICENSE)
