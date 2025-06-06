import argparse
import pexpect
import os
import sys

from patch import g15_5530_patch
from patch import g15_5520_patch
from patch import g15_5515_patch
from patch import g15_5511_patch
from patch import g16_7630_patch
parser = argparse.ArgumentParser(
                    prog='Dell Fan Controller',
                    description='Just Controll Fanspeed from commandline',
                    epilog='Implemented This because nobody wanted to.')
parser.add_argument('action')
parser.add_argument('fanspeed1')
parser.add_argument('fanspeed2')
args = parser.parse_args()

class Fan():

    def __init__(self):
        self.logfile = open("/tmp/dell-g-series-controller.log","w")
        self.acpi_cmd = "echo \"\\_SB.AMW3.WMAX 0 {} {{{}, {}, {}, 0x00}}\" | tee /proc/acpi/call; cat /proc/acpi/call"
        self.shell = pexpect.spawn('bash', encoding='utf-8', logfile=self.logfile, env=None, args=["--noprofile", "--norc"])

    def shell_exec(self, cmd : str):
        print("Bash: Executing {}".format(cmd))
        self.shell.sendline(cmd)
        self.shell.expect("[#$] ")
        result = self.shell.before
        result = result.split('\n')
        for line in result[1:]: #First line is the command that was sent
            print(line)
        return result


    def _check_laptop_model(self):
        """Check for supported laptop model"""

        # Detect Intel models
        self.acpi_cmd = "echo \"\\_SB.AMWW.WMAX 0 {} {{{}, {}, {}, 0x00}}\" | tee /proc/acpi/call; cat /proc/acpi/call"
        laptop_model=self.acpi_call("get_laptop_model")

        # Check if G15 5530
        if (laptop_model == "0x0"):
            # TODO - VERIFY-ME - Is "0x0" really the expected response, or should we use a different ACPI call for this model?
            print("Detected dell g15 5530. Laptop model: 0x{}".format(laptop_model))
            self.is_dell_g_series = True
            self.is_keyboard_supported = True
            self.model = "G15 5530"
            g15_5530_patch(self)
            return

        # Check if G15 5520
        if (laptop_model == "0x12c0"):
            print("Detected dell g15 5520. Laptop model: 0x{}".format(laptop_model))
            self.is_dell_g_series = True
            self.is_keyboard_supported = False
            self.model = "G15 5520"
            g15_5520_patch(self)
            return

        # Check if G15 5511
        if (laptop_model == "0xc80"):
            print("Detected dell g15 5511. Laptop model: 0x{}".format(laptop_model))
            self.is_dell_g_series = True
            self.is_keyboard_supported = True
            self.model = "G15 5511"
            g15_5511_patch(self)
            return

        # Check if G16 7630
        if (laptop_model == "0x0"):
            # TODO - VERIFY-ME - Is "0x0" really the expected response, or should we use a different ACPI call for this model?
            print("Detected dell g16 7630. Laptop model: 0x{}".format(laptop_model))
            self.is_dell_g_series = True
            self.is_keyboard_supported = False
            self.model = "G16 7630"
            g16_7630_patch(self)
            return

        # Detect AMD models
        self.acpi_cmd = "echo \"\\_SB.AMW3.WMAX 0 {} {{{}, {}, {}, 0x00}}\" | tee /proc/acpi/call; cat /proc/acpi/call"
        laptop_model=self.acpi_call("get_laptop_model")

        # Check if G15 5525
        if (laptop_model == "0x12c0"):
            print("Detected dell g15 5525. Laptop model: 0x{}".format(laptop_model))
            self.is_dell_g_series = True
            self.is_keyboard_supported = True
            self.model = "G15 5525"
            return

        # Check if G15 5515
        if (laptop_model == "0xc80"):
            print("Detected dell g15 5515. Laptop model: 0x{}".format(laptop_model))
            self.is_dell_g_series = True
            self.is_keyboard_supported = True
            self.model = "G15 5515"
            g15_5515_patch(self)


    def init_acpi_call(self):
        self.power_modes_dict = {
            "USTT_Balanced" : "0xa0",
            "USTT_Performance" : "0xa1",
            # "USTT_Cool" : "0xa2",   #Does not work
            "USTT_Quiet" : "0xa3",
            "USTT_FullSpeed": "0xa4",
            "USTT_BatterySaver" : "0xa5",
            "G Mode" : "0xab",
            "Manual" : "0x0",
        }

        self.acpi_call_dict = {
            "get_laptop_model" : ["0x1a", "0x02", "0x02"],
            "get_power_mode" : ["0x14", "0x0b", "0x00"],
            "set_power_mode" : ["0x15", "0x01"],    #To be used with a parameter
            "toggle_G_mode" : ["0x25", "0x01"],
            "get_G_mode" : ["0x25", "0x02"],
            "set_fan1_boost" : ["0x15", "0x02", "0x32"],            #To be used with a parameter
            "get_fan1_boost" : ["0x14", "0x0c", "0x32"],
            "get_fan1_rpm" : ["0x14", "0x05", "0x32"],
            "get_cpu_temp" : ["0x14", "0x04", "0x01"],
            "set_fan2_boost" : ["0x15", "0x02", "0x33"],            #To be used with a parameter
            "get_fan2_boost" : ["0x14", "0x0c", "0x33"],
            "get_fan2_rpm" : ["0x14", "0x05", "0x33"],
            "get_gpu_temp" : ["0x14", "0x04", "0x06"]
        }

        print("Attempting to create elevated bash subprocess.")
        # Create a shell subprocess (root needed for power related functions)
        self.shell = pexpect.spawn('bash', encoding='utf-8', logfile=self.logfile, env=None, args=["--noprofile", "--norc"])
        self.shell.expect("[#$] ")
        self.shell_exec(" export HISTFILE=/dev/null; history -c")
        #Elevate privileges (pkexec is needed)
        self.shell_exec("pkexec bash --noprofile --norc")
        self.shell_exec(" export HISTFILE=/dev/null; history -c")
        #Check if root or not
        self.is_root = (self.shell_exec("whoami")[1].find("root") != -1)
        if not self.is_root:
            print("Bash shell is NOT root. Disabling ACPI methods...")
            return

        print("Sh shell is root. Enabling ACPI methods...")

        self._check_laptop_model()

        if self.is_dell_g_series:
            print("Laptop model is supported.")

    def parse_shell_exec(self,line:str):
        return line[line.find('\r')+1:line.find('\x00')] #Read between carriage return and end of the line (disregard color)

    def acpi_call(self, cmd, arg1="0x00", arg2="0x00"):
        args = self.acpi_call_dict[cmd]
        if len(args)==4:
            cmd_current = self.acpi_cmd.format(args[0], args[1], args[2], args[3])
        elif len(args)==3:
            cmd_current = self.acpi_cmd.format(args[0], args[1], args[2], arg1)
        elif len(args)==2:
            cmd_current = self.acpi_cmd.format(args[0], args[1], arg1, arg2)
        else:
            cmd_current=""
        return self.parse_shell_exec(self.shell_exec(cmd_current)[2])  #Return parsed second line



fan = Fan()
fan.init_acpi_call()
if args.action == 'set':
    # , args.fanspeed2
    fan1_last_boost = fan.acpi_call("get_fan1_boost")
    new_val = int(args.fanspeed1)
    fan.acpi_call("set_fan1_boost","0x{:2X}".format(new_val))
    fan1_new_boost = fan.acpi_call("get_fan1_boost")
    print("Fan1 Boost: {:.0f}% to {:.0f}%.".format(int(fan1_last_boost,0)/0xff*100,int(fan1_new_boost,0)/0xff*100))
    fan2_last_boost = fan.acpi_call("get_fan2_boost")
    new_val = int(args.fanspeed2)
    fan.acpi_call("set_fan2_boost","0x{:2X}".format(new_val))
    fan2_new_boost = fan.acpi_call("get_fan2_boost")
    print("Fan1 Boost: {:.0f}% to {:.0f}%.".format(int(fan2_last_boost,0)/0xff*100,int(fan2_new_boost,0)/0xff*100))
else:
    fan1_rpm = fan.acpi_call("get_fan1_rpm")
    cpu_temp = fan.acpi_call("get_cpu_temp")
    fan2_rpm = fan.acpi_call("get_fan2_rpm")
    gpu_temp = fan.acpi_call("get_gpu_temp")
    print("{} RPM, {} °C".format(int(fan1_rpm,0),int(cpu_temp,0)))
    print("{} RPM, {} °C".format(int(fan2_rpm,0),int(gpu_temp,0)))
