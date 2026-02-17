import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import assembler
from cpu import CPU


class SimulatorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("16-Bit RISC Processor Simulator - Editor Version")
        self.root.geometry("1300x750")
        self.root.configure(bg="#f0f0f0")

        self.cpu = CPU()
        self.program_loaded = False

        # Create Interface
        self.create_widgets()

    def create_widgets(self):
        # --- MAIN STRUCTURE: PANED WINDOW ---
        self.paned_window = tk.PanedWindow(
            self.root, orient=tk.HORIZONTAL, sashwidth=5, bg="#cfd8dc"
        )
        self.paned_window.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # ==========================================================
        # LEFT PANEL: ASSEMBLY EDITOR
        # ==========================================================
        left_frame = tk.Frame(self.paned_window, bg="white", relief=tk.SUNKEN, bd=1)
        self.paned_window.add(left_frame, width=400)

        # Title
        lbl_editor = tk.Label(
            left_frame,
            text="📝 Assembly Code Editor",
            bg="#37474f",
            fg="white",
            font=("Segoe UI", 12, "bold"),
            pady=8,
        )
        lbl_editor.pack(fill=tk.X)

        # Text Area
        self.txt_editor = scrolledtext.ScrolledText(
            left_frame, font=("Consolas", 11), undo=True, wrap=tk.NONE
        )
        self.txt_editor.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Default Code
        default_code = """# Test Program
addi R1, R0, 5      # R1 = 5
addi R2, R0, 3      # R2 = 3
add R3, R1, R2      # R3 = 8
sub R4, R1, R2      # R4 = 2
sw R3, 10(R0)       # Mem[10] = 8
"""
        self.txt_editor.insert(tk.END, default_code)

        # Control Buttons
        editor_btn_frame = tk.Frame(left_frame, bg="white")
        editor_btn_frame.pack(fill=tk.X, padx=5, pady=5)

        btn_compile = tk.Button(
            editor_btn_frame,
            text="⚙️ Assemble and Load",
            command=self.compile_and_load,
            bg="#2196f3",
            fg="white",
            font=("Segoe UI", 11, "bold"),
            height=2,
        )
        btn_compile.pack(fill=tk.X)

        # ==========================================================
        # RIGHT PANEL: SIMULATION VISUALIZATION
        # ==========================================================
        right_frame = tk.Frame(self.paned_window, bg="#f0f0f0")
        self.paned_window.add(right_frame)

        # 1. TOP SECTION: PIPELINE VISUALIZATION
        pipeline_frame = tk.LabelFrame(
            right_frame,
            text="Pipeline Stages",
            bg="white",
            font=("Arial", 10, "bold"),
        )
        pipeline_frame.pack(fill=tk.X, pady=5, padx=5)

        self.pipeline_labels = {}
        stages = ["IF", "ID", "EX", "MEM", "WB"]

        for i, stage in enumerate(stages):
            frame = tk.Frame(
                pipeline_frame, bg="#e1f5fe", relief=tk.RAISED, borderwidth=1
            )
            frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

            lbl_title = tk.Label(
                frame, text=stage, bg="#0277bd", fg="white", font=("Arial", 12, "bold")
            )
            lbl_title.pack(fill=tk.X)

            # Content
            lbl_content = tk.Label(
                frame, text="Empty", bg="#e1f5fe", height=4, justify=tk.LEFT
            )
            lbl_content.pack(fill=tk.BOTH, expand=True)
            self.pipeline_labels[stage] = lbl_content

        # 2. MIDDLE SECTION: REGISTER AND MEMORY
        middle_frame = tk.Frame(right_frame, bg="#f0f0f0")
        middle_frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)

        # Left: Register File
        reg_frame = tk.LabelFrame(
            middle_frame, text="Register File (R0-R7)", bg="white"
        )
        reg_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        self.reg_vars = []
        for i in range(8):
            row = tk.Frame(reg_frame, bg="white")
            row.pack(fill=tk.X, pady=2)
            tk.Label(
                row, text=f"R{i}:", width=5, bg="white", font=("Consolas", 10, "bold")
            ).pack(side=tk.LEFT)
            var = tk.StringVar(value="0")
            tk.Label(
                row, textvariable=var, bg="#fff9c4", width=15, relief=tk.SUNKEN
            ).pack(side=tk.LEFT, padx=5)
            self.reg_vars.append(var)

        # Right: Data Memory
        mem_frame = tk.LabelFrame(
            middle_frame, text="Data Memory (First 32 Bytes)", bg="white"
        )
        mem_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

        self.mem_vars = []
        for i in range(0, 32, 2):
            row = tk.Frame(mem_frame, bg="white")
            row.pack(fill=tk.X, pady=1)
            tk.Label(
                row, text=f"Addr {i}:", width=8, bg="white", font=("Consolas", 9)
            ).pack(side=tk.LEFT)
            var = tk.StringVar(value="0")
            tk.Label(
                row, textvariable=var, bg="#e0f2f1", width=10, relief=tk.SUNKEN
            ).pack(side=tk.LEFT)
            self.mem_vars.append(var)

        # 3. BOTTOM SECTION: CONTROLS AND LOG
        control_frame = tk.Frame(right_frame, bg="#f0f0f0")
        control_frame.pack(fill=tk.X, pady=10, padx=5)

        btn_step = tk.Button(
            control_frame,
            text="▶ Step Forward",
            command=self.step_cpu,
            bg="#4caf50",
            fg="white",
            font=("Arial", 11, "bold"),
            height=2,
        )
        btn_step.pack(side=tk.LEFT, padx=5)

        btn_reset = tk.Button(
            control_frame,
            text="🔄 Reset Simulation",
            command=self.reset_cpu,
            bg="#f44336",
            fg="white",
            font=("Arial", 11, "bold"),
            height=2,
        )
        btn_reset.pack(side=tk.LEFT, padx=5)

        # Cycle and Status
        status_frame = tk.Frame(control_frame, bg="#f0f0f0")
        status_frame.pack(side=tk.RIGHT, padx=20)

        self.lbl_cycle = tk.Label(
            status_frame, text="Cycle: 0", font=("Arial", 14, "bold"), bg="#f0f0f0"
        )
        self.lbl_cycle.pack()

        self.lbl_status = tk.Label(
            status_frame,
            text="Status: Ready",
            font=("Arial", 10),
            bg="#f0f0f0",
            fg="green",
        )
        self.lbl_status.pack()

    # =================================================================
    # FUNCTIONALITY METHODS
    # =================================================================

    def compile_and_load(self):
        """Compiles code from editor and loads it into the CPU."""
        code_text = self.txt_editor.get("1.0", tk.END)

        try:
            with open("program.asm", "w", encoding="utf-8") as f:
                f.write(code_text)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file:\n{e}")
            return

        self.load_program()
        self.update_ui()

    def load_program(self):
        try:
            filename = "program.asm"
            machine_code = assembler.assemble(filename)
            self.cpu = CPU()  # Reset CPU
            self.cpu.load_program(machine_code)
            self.program_loaded = True

            messagebox.showinfo(
                "Success",
                "Code assembled and loaded successfully!\nPress 'Step Forward' to start simulation.",
            )
            self.lbl_cycle.config(text="Cycle: 0")
            self.lbl_status.config(text="Status: Ready", fg="green")

        except Exception as e:
            self.program_loaded = False
            messagebox.showerror("Assembly Error", f"Error in code:\n{e}")

    def reset_cpu(self):
        """Resets the simulation."""
        if self.program_loaded:
            self.compile_and_load()
        else:
            self.cpu = CPU()
            self.update_ui()

    def step_cpu(self):
        if not self.program_loaded:
            messagebox.showwarning(
                "Warning", "Please assemble and load the code first!"
            )
            return

        if self.cpu.is_program_finished():
            messagebox.showinfo("Program Finished", "All instructions executed.")
            return

        cycle_executed = self.cpu.run_single_cycle()

        if not cycle_executed:
            if self.cpu.same_pc_count >= self.cpu.max_cycles_same_pc:
                messagebox.showwarning(
                    "Infinite Loop Detected",
                    f"Program loop detected!\nStuck at PC={self.cpu.pc} for {self.cpu.same_pc_count} cycles.\n\nSimulation stopped.",
                )
            else:
                messagebox.showinfo("Program Finished", "All instructions executed.")

        self.update_ui()

    def update_ui(self):
        # 1. Update Cycle and Status
        self.lbl_cycle.config(text=f"Cycle: {self.cpu.clock_cycle}")

        if self.cpu.is_program_finished():
            if self.cpu.same_pc_count >= self.cpu.max_cycles_same_pc:
                self.lbl_status.config(text="Status: Infinite Loop Detected", fg="red")
            else:
                self.lbl_status.config(text="Status: Program Finished", fg="red")
        elif not self.cpu.is_running:
            self.lbl_status.config(text="Status: Stopped", fg="orange")
        else:
            self.lbl_status.config(text="Status: Running", fg="green")

        # 2. Update Registers
        for i in range(8):
            val = self.cpu.registers.read(i)
            self.reg_vars[i].set(f"{val} (0x{val:X})")

        # 3. Update Memory
        for i, var in enumerate(self.mem_vars):
            addr = i * 2
            val = self.cpu.data_memory.read_word(addr)
            var.set(str(val))

        # 4. Update Pipeline Info
        # IF Stage
        if_inst = self.cpu.if_id_next["Inst"]
        if_pc = (
            (self.cpu.if_id_next["PC"] - 1)
            if self.cpu.if_id_next["PC"] > 0
            else self.cpu.pc
        )
        if if_inst == 0:
            self.pipeline_labels["IF"].config(text=f"PC: {self.cpu.pc}\n(NOP/Empty)")
        else:
            self.pipeline_labels["IF"].config(
                text=f"PC: {if_pc}\nInst: {if_inst:016b}\n(Hex: 0x{if_inst:04X})"
            )

        # ID Stage
        inst_id = self.cpu.if_id["Inst"]
        if inst_id == 0:
            self.pipeline_labels["ID"].config(text="(NOP/Empty)")
        else:
            self.pipeline_labels["ID"].config(
                text=f"Inst: {inst_id:016b}\n(Hex: 0x{inst_id:04X})"
            )

        # EX Stage
        if self.cpu.id_ex["Opcode"] == 0 and self.cpu.id_ex["Funct"] == 0:
            ex_info = "(NOP/Empty)"
        else:
            ex_info = f"ALUOp: {self.cpu.id_ex['ALUOp']}\nRs: R{self.cpu.id_ex['Rs']}\nRt: R{self.cpu.id_ex['Rt']}"
            if self.cpu.id_ex["RegDst"]:
                ex_info += f"\nDest: Rd (R{self.cpu.id_ex['Rd']})"
            else:
                ex_info += f"\nDest: Rt (R{self.cpu.id_ex['Rt']})"
        self.pipeline_labels["EX"].config(text=ex_info)

        # MEM Stage
        if (
            self.cpu.ex_mem["RegWrite"] == 0
            and self.cpu.ex_mem["MemWrite"] == 0
            and self.cpu.ex_mem["MemRead"] == 0
        ):
            mem_info = "(NOP/Empty)"
        else:
            mem_info = f"ALU Res: {self.cpu.ex_mem['ALUResult']}"
            if self.cpu.ex_mem["MemWrite"]:
                mem_info += "\nWRITE MEM"
            elif self.cpu.ex_mem["MemRead"]:
                mem_info += "\nREAD MEM"
            else:
                mem_info += "\n(No Access)"
        self.pipeline_labels["MEM"].config(text=mem_info)

        # WB Stage
        wb_info = ""
        if self.cpu.mem_wb["RegWrite"]:
            wb_info = f"Write Reg: R{self.cpu.mem_wb['WriteReg']}\n"
            if self.cpu.mem_wb["MemtoReg"]:
                wb_info += f"Data: {self.cpu.mem_wb['ReadData']} (Mem)"
            else:
                wb_info += f"Data: {self.cpu.mem_wb['ALUResult']} (ALU)"
        else:
            wb_info = "No Write"
        self.pipeline_labels["WB"].config(text=wb_info)


if __name__ == "__main__":
    root = tk.Tk()
    app = SimulatorGUI(root)
    root.mainloop()
