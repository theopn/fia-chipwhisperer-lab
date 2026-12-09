# Code from:
# https://github.com/daveti/code/blob/main/CS592-FIA_Voltage_Glitching_CWNano.ipynb
# with minor modifications
# NOTE: This lab references some (commercial) training material on
# ChipWhisperer.io. You can freely execute and use the lab per the open-source
# license (including using it in your own courses if you distribute similarly),
# but you must maintain notice about this source location. Consider joining our
# training course to enjoy the full experience.


# command-line options; the defaults are the notebook's values
import argparse
parser = argparse.ArgumentParser(description="Voltage glitching on the ChipWhisperer-Nano.")
parser.add_argument("--repeat", nargs=2, type=int, default=[1, 5], metavar=("MIN", "MAX"),
                    help="range of glitch widths to try, inclusive (default: 1 5)")
parser.add_argument("--offset", nargs=2, type=int, default=[1, 100], metavar=("MIN", "MAX"),
                    help="range of glitch offsets to try, inclusive (default: 1 100)")
parser.add_argument("--tries", type=int, default=3, help="attempts per setting (default: 3)")
args = parser.parse_args()


# --- Cell 1 ---
# Setup your CWnano
SCOPETYPE = 'CWNANO'
PLATFORM = 'CWNANO'
SS_VER = 'SS_VER_2_1'


# --- Cell 2 ---
# %run "../../Setup_Scripts/Setup_Generic.ipynb"
import chipwhisperer as cw

try:
    if not scope.connectStatus:
        scope.con()
except NameError:
    scope = cw.scope()

try:
    if SS_VER == "SS_VER_2_1":
        target_type = cw.targets.SimpleSerial2
    elif SS_VER == "SS_VER_2_0":
        raise OSError("SS_VER_2_0 is deprecated. Use SS_VER_2_1")
    else:
        target_type = cw.targets.SimpleSerial
except:
    SS_VER="SS_VER_1_1"
    target_type = cw.targets.SimpleSerial

try:
    target = cw.target(scope, target_type)
except:
    print("INFO: Caught exception on reconnecting to target - attempting to reconnect to scope first.")
    print("INFO: This is a work-around when USB has died without Python knowing. Ignore errors above this line.")
    scope = cw.scope()
    target = cw.target(scope, target_type)


print("INFO: Found ChipWhisperer😍")

if "STM" in PLATFORM or PLATFORM == "CWLITEARM" or PLATFORM == "CWNANO":
    prog = cw.programmers.STM32FProgrammer
elif PLATFORM == "CW303" or PLATFORM == "CWLITEXMEGA":
    prog = cw.programmers.XMEGAProgrammer
elif "neorv32" in PLATFORM.lower():
    prog = cw.programmers.NEORV32Programmer
elif "SAM4S" in PLATFORM or PLATFORM == "CWHUSKY":
    prog = cw.programmers.SAM4SProgrammer
else:
    prog = None

import time
time.sleep(0.05)
scope.default_setup()

def reset_target(scope):
    if PLATFORM == "CW303" or PLATFORM == "CWLITEXMEGA":
        scope.io.pdic = 'low'
        time.sleep(0.1)
        scope.io.pdic = 'high_z' #XMEGA doesn't like pdic driven high
        time.sleep(0.1) #xmega needs more startup time
    elif "neorv32" in PLATFORM.lower():
        raise IOError("Default iCE40 neorv32 build does not have external reset - reprogram device to reset")
    elif PLATFORM == "CW308_SAM4S" or PLATFORM == "CWHUSKY":
        scope.io.nrst = 'low'
        time.sleep(0.25)
        scope.io.nrst = 'high_z'
        time.sleep(0.25)
    else:  
        scope.io.nrst = 'low'
        time.sleep(0.05)
        scope.io.nrst = 'high_z'
        time.sleep(0.05)


# --- Cell 3 ---
# This step builds the firmware for the target
# Q1: what is the target?
# Q2: what does the firmware do?


# --- Cell 4 ---
# %%bash make cell removed; the prebuilt firmware is in firmware/


# --- Cell 5 ---
# Flash the firmware into the target
fw_path = "firmware/simpleserial-glitch-{}.hex".format(PLATFORM)
cw.program_target(scope, prog, fw_path)


# --- Cell 6 ---
# Setup the CWnano capture device
scope.io.clkout = 7.5E6
def reboot_flush():            
    scope.io.nrst = False
    time.sleep(0.05)
    scope.io.nrst = "high_z"
    time.sleep(0.05)
    #Flush garbage too
    target.flush()


# --- Cell 7 ---
# You can print out the current setting
print(scope)


# --- Cell 8 ---
# Make sure the capturing device is working
# Make sure the target is working
reboot_flush()
scope.arm()
target.simpleserial_write("g", bytearray([]))
scope.capture()
val = target.simpleserial_read_witherrors('r', 4, glitch_timeout=10)#For loop check
valid = val['valid']
if valid:
    response = val['payload']
    raw_serial = val['full_response']
    error_code = val['rv']
print(val)


# --- Cell 9 ---
# Setup easy displaying widgets
gc = cw.GlitchController(groups=["success", "reset", "normal"], parameters=["repeat", "ext_offset"])
# gc.display_stats()  # deleted because it needs Jupyter widgets


# --- Cell 10 ---
# gc.glitch_plot(plotdots={"success":"+g", "reset":"xr", "normal":None})


# --- Cell 11 ---
# The glitching script
from importlib import reload
import chipwhisperer.common.results.glitch as glitch
from tqdm.notebook import trange
import struct

g_step = 1

gc.set_global_step(g_step)

# "repeat" decides the length of the glitch
# E.g.,
# repeat=0: glitching is disabled
# repeat=1: glitching 8.3ns (roughly)
# ...
# repeat=10: glitching 83ns (roughly)
#
# "ext_offset" decides when the glitch is introduced
# E.g.,
# ext_offset=1: after 8.3ns (roughly)
# ...
# ext_offset=100: after 830ns (roughly)
#
# TL;DR: if the glitching is too short, errors wont be triggered.
# If the glitching is too strong, the target device will be reset.
# Same applies to the timing of the glitching (too early or too late)
# Try to figure out the best combo for these two parameters by doing a 2D search

my_repeat_min, my_repeat_max = args.repeat
my_ext_offset_min, my_ext_offset_max = args.offset
gc.set_range("repeat", my_repeat_min, my_repeat_max)
gc.set_range("ext_offset", my_ext_offset_min, my_ext_offset_max)
scope.glitch.repeat = 0

reboot_flush()
sample_size = 1
for glitch_setting in gc.glitch_values():
    scope.glitch.repeat = glitch_setting[0]
    scope.glitch.ext_offset = glitch_setting[1]
    successes = 0
    resets = 0
    for i in range(args.tries):
        target.flush()
            
        scope.arm()
        
        #Do glitch loop
        target.simpleserial_write("g", bytearray([]))
        
        ret = scope.capture()
        
        val = target.simpleserial_read_witherrors('r', 4, glitch_timeout=10)#For loop check
        
        if ret:
            print('Timeout - no trigger')
            gc.add("reset")
            resets += 1

            #Device is slow to boot?
            reboot_flush()

        else:
            if val['valid'] is False:
                reboot_flush()
                gc.add("reset")
                resets += 1
            else:
                gcnt = struct.unpack("<I", val['payload'])[0]
                
                if gcnt != 2500: #for loop check
                    gc.add("success")
                    print(gcnt)
                    successes += 1
                else:
                    gc.add("normal")
    if successes > 0:                
        print("successes = {}, resets = {}, repeat = {}, ext_offset = {}".format(successes, resets, scope.glitch.repeat, scope.glitch.ext_offset))
print("Done glitching")


# --- Cell 12 ---
# Take a look at the plot again
# Figure out the best parameter combo
# Save figure as html

# plotdots come from the Cell 10 call that was removed.
import os
import webbrowser
import holoviews as hv
plot = gc.plot_2d(plotdots={"success":"+g", "reset":"xr", "normal":None}, alpha=False)
os.makedirs("results", exist_ok=True)
hv.save(plot, "results/glitch_plot.html")
webbrowser.open("file://" + os.path.abspath("results/glitch_plot.html"))


# --- Cell 13 ---
# Shutdown your CWnano gracefully
scope.dis()
target.dis()
