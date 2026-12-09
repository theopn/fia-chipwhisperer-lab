# Voltage Glitching using ChipWhispererNano (Theo's Version for Lazy People)

This is based on Prof. Dave Tian's post: https://davejingtian.org/2026/11/30/voltage-glitching-using-chipwhisperernano/

I compiled the firmware myself and turned the Jupyter notebook into a Python code, so all you have to do is:

1. Plug the thingy in
2. Up arrow, change some values, enter

## Setup (macOS)

I used `uv` to install all Python packages.

```sh
brew install uv libusb
git clone https://github.com/theopn/fia-chipwhisperer-lab.git
cd fia-chipwhisperer-lab
uv sync
```

## Setup (NixOS)

1. Add the following `udev` rule package somewhere in your NixOS config
    ```nix
    services.udev.packages = [ pkgs.python3Packages.chipwhisperer ];
    ```
2. Run the following
    ```sh
    git clone https://github.com/theopn/fia-chipwhisperer-lab.git
    cd fia-chipwhisperer-lab
    nix develop
    ```
3. Instead of `uv run lab.py`, simply do `python lab.py`

## Setup (Other x86 Linux)

TODO

## Running the Lab

> [!NOTE]
> The code in `lab.py` is non-Jupyter version of Dave's Lab code (https://github.com/daveti/code/blob/main/CS592-FIA_Voltage_Glitching_CWNano.ipynb).

Connect the ChipWhispererNano into your computer; USB C-to-C cable doesn't seem to work reliably, so use the one provided with the box and a USB-C adapter if needed (that worked for my Mac Mini).

And run:

```sh
uv run lab.py
```

Internal operations:
1. Connects to the Nano's capture side (Atmel SAM4S) as `scope` and its target (STM32F0) as `target`
2. Flashes the firmware to the target
3. Sets the target clock and defines `reboot_flush()`, which resets the target when it crashes
4. Prints the settings
5. Runs the target loop once; 2500 is expected
6. Does the glitch sweep
7. Saves the plot to `results/glitch_plot.html` and opens it in your browser
8. Disconnects

### Arguments

Above `uv run lab.py` runs the default glitch sweep with repeat=[1,5] and ext_offset=[1,100].
1 is roughly 8.3ns, so `repeat=5, offset=100` introduces glitch of length (up to) 41.5ns at (up to) 830ns into the execution.
It will probably fail, and the point of the lab is to find the optimal length (that is long enough to trigger fault but short enough not to reset the target) and optimal offset by running 2D search.

I know you don't want to open an editor and change the values yourself, so I made them into command line arguments that does 2D search for you:

```sh
uv run lab.py [--repeat MIN MAX] [--offset MIN MAX] [--tries N]
```

- `--repeat` : `--repeat 1 10` tries glitch length 1 to 10
- `--offset`: `--offset 1 100 tries glitch length 1 to 100`
- `--tries`: number of attempt per combo, default 3

### My Trial

First, do a wide sweep with tries 1 or 2:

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

Obviously it's non-deterministic, so when I tried 10 minutes later, this combo was doing pretty badly.

## How to build the firmware myself

```sh
brew install --cask gcc-arm-embedded
git clone --depth 1 https://github.com/newaetech/chipwhisperer.git
cd chipwhisperer/firmware/mcu/simpleserial-glitch

make PLATFORM=CWNANO CRYPTO_TARGET=NONE SS_VER=SS_VER_2_1 -j

cp simpleserial-glitch-CWNANO.hex /path/to/fia-chipwhisperer-lab/firmware/
```

### What does the firmware do??

From: https://github.com/newaetech/chipwhisperer/blob/develop/firmware/mcu/simpleserial-glitch/simpleserial-glitch.c

```c
uint8_t glitch_loop(uint8_t* in, uint8_t len)
#endif
{
    volatile uint16_t i, j;
    volatile uint32_t cnt;
    cnt = 0;
    trigger_high();
    for(i=0; i<50; i++){
        for(j=0; j<50; j++){
            cnt++;
        }
    }
    trigger_low();
    simpleserial_put('r', 4, (uint8_t*)&cnt);
#if SS_VER == SS_VER_2_1
    return (cnt != 2500) ? 0x10 : 0x00;
```

