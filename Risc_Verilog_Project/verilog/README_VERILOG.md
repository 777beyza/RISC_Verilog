Verilog Simulation Guide
This project can be compiled and run using Icarus Verilog.

Quick Start
Running on Windows
Method 1: Batch Script (Easy)

PowerShell

cd verilog
.\run_sim.bat
OR

DOS

cd verilog
run_sim.bat
Method 2: PowerShell Script

PowerShell

cd verilog
.\run_sim.ps1
Method 3: Manual Commands

Compilation (Compile):

Bash

cd verilog
iverilog -o sim/cpu_sim.vvp -I src src/defines.v src/alu.v src/control_unit.v src/data_mem.v src/hazard_unit.v src/instr_mem.v src/register_file.v src/processor.v tb/processor_tb.v
Running Simulation:

Bash

vvp sim/cpu_sim.vvp
File Structure
verilog/
├── src/              # Source code files
│   ├── defines.v     # Constants and macros
│   ├── alu.v         # ALU module
│   ├── control_unit.v
│   ├── data_mem.v
│   ├── hazard_unit.v
│   ├── instr_mem.v
│   ├── register_file.v
│   └── processor.v   # Main processor module
├── tb/               # Testbench
│   └── processor_tb.v
├── sim/              # Simulation outputs (automatically generated)
│   ├── cpu_sim.vvp   # Compiled simulation file
│   └── cpu_wave.vcd  # Waveform file (for GTKWave)
└── program.mem       # Program memory content
Waveform Viewing
You can open the sim/cpu_wave.vcd file generated after simulation using GTKWave:

Bash

gtkwave sim/cpu_wave.vcd
Troubleshooting
"iverilog: command not found" error
Ensure Icarus Verilog is added to your PATH.

Check in PowerShell: Get-Command iverilog

To add to PATH: System Settings > Environment Variables

Compilation errors
Ensure all source files are located in the src/ directory.

Check that the defines.v file is in the correct location.

Read the error messages carefully.

Simulation output not visible
Check the terminal output (monitor and display commands).

Check if the VCD file was generated: Test-Path sim/cpu_wave.vcd

Command Explanations
iverilog: Compiles the Verilog code, creates a .vvp file.   - -o: Output file name.   - -I src: Include path (for defines.v).  

vvp: Runs the compiled simulation.   - Displays terminal output.   - Generates a VCD file (if $dumpfile exists in the testbench).

Testbench Features
The processor_tb.v testbench:

Generates a 100 MHz clock signal (10ns period).

Controls the reset signal.

Runs the simulation for 500ns.

Displays PC, instruction, ALU result, and register values at every clock cycle.

Generates a VCD file (for GTKWave).