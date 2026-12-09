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

Above `uv run lab.py` runs the default glitch sweep with repeat=[1,5] and ext_offset=[1,100].
1 is roughly 8.3ns, so `repeat=5, offset=100` introduces glitch of length 4.15ns at 830ns into the execution.
It will probably fail, and the lab does 2D search within the range and plot so that you can find the most suitable values.

I know you don't want to open an editor and change the values yourself, so I made them into command line arguments that does 2D search for you:

```sh
uv run lab.py [--repeat MIN MAX] [--offset MIN MAX] [--tries N]
```

- `--repeat` : `--repeat 1 10` tries glitch length 1 to 10
- `--offset`: `--offset 1 100 tries glitch length 1 to 100`
- `--tries`: number of attempt per combo, default 3

For example, if you try the following:

```sh
uv run lab.py --repeat 9 14 --offset 1 500 --tries 1
```

You get a plot that looks like this:

![trial 0](./example/trial-0.jpg)

So we know that repeat=12 is the minimum number of length to reliably glitch.
Zooming in, I saw a lot of resets but one success in offset=202.

![trial 0](./example/trial-0-zoom.jpg)

Should we try that?

```sh
uv run lab.py --repeat 12 12 --offset 202 202 --tries 50
```

![trial 1](./example/trial-1.jpg)

Not bad.
