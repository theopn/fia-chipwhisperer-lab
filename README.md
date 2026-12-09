# Voltage Glitching using ChipWhispererNano (Theo's Version for Lazy People)

This is based on Prof. Dave Tian's post: https://davejingtian.org/2026/11/30/voltage-glitching-using-chipwhisperernano/

The repository includes pre-built firmware and one-stop 

## Setup (macOS)

I used `uv` to install all Python packages, so you need that.

```sh
brew install uv libusb
git clone https://github.com/theopn/fia-chipwhisperer-lab.git
cd fia-chipwhisperer-lab
uv sync
```

## Running the Lab

These are non-Jupyter version of Dave's Lab code (https://github.com/daveti/code/blob/main/CS592-FIA_Voltage_Glitching_CWNano.ipynb).

```sh
uv run lab.py
```

Internal operations:
1. Connect & opens NaNo's capture side (Atmel SAM4S) as `scope` and target (STM32F0) as `target`
2. Flashes the firmware to the target
3. Set up the capture device, resets any leftover data
4. Print the settings
5. Runs the target loop once; 2500 is expected from the target
6. Do the glitch sweep
7. Turns the glitching off and disconnects
8. Saves the result and prints a summary

### Arguments

