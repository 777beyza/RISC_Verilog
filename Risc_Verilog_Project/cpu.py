# cpu.py (FINAL v3.0 - STALL & FLUSH & FORWARDING)
import isa
from memory import RegisterFile, DataMemory


class CPU:
    def __init__(self):
        self.pc = 0
        self.registers = RegisterFile()
        self.data_memory = DataMemory()
        self.instruction_memory = []
        self.clock_cycle = 0
        self.is_running = False

        # --- KONTROL BAYRAKLARI ---
        self.flush_pipeline = False  # Control Hazard için
        self.stall_pipeline = False  # Load-Use Hazard için
        
        # --- SONSUZ DÖNGÜ TESPİTİ ---
        self.last_pc = -1  # Son PC değeri
        self.same_pc_count = 0  # Aynı PC'de kaç cycle geçirdik
        self.max_cycles_same_pc = 10  # Aynı PC'de maksimum cycle sayısı

        # --- PIPELINE REGISTERLARI ---
        self.if_id = {"PC": 0, "Inst": 0}
        self.if_id_next = {"PC": 0, "Inst": 0}

        self.id_ex = {
            "PC": 0,
            "RegWrite": 0,
            "MemtoReg": 0,
            "MemRead": 0,
            "MemWrite": 0,
            "Branch": 0,
            "ALUOp": 0,
            "ALUSrc": 0,
            "RegDst": 0,
            "ReadData1": 0,
            "ReadData2": 0,
            "Imm": 0,
            "Rs": 0,
            "Rt": 0,
            "Rd": 0,
            "Opcode": 0,
            "Funct": 0,
            "Jump": 0,
        }
        self.id_ex_next = self.id_ex.copy()

        self.ex_mem = {
            "RegWrite": 0,
            "MemtoReg": 0,
            "MemRead": 0,
            "MemWrite": 0,
            "Branch": 0,
            "Zero": 0,
            "ALUResult": 0,
            "WriteData": 0,
            "WriteReg": 0,
            "TargetAddr": 0,
        }
        self.ex_mem_next = self.ex_mem.copy()

        self.mem_wb = {
            "RegWrite": 0,
            "MemtoReg": 0,
            "ReadData": 0,
            "ALUResult": 0,
            "WriteReg": 0,
        }
        self.mem_wb_next = self.mem_wb.copy()

    def load_program(self, machine_code):
        self.instruction_memory = machine_code
        self.is_running = True
        self.last_pc = -1
        self.same_pc_count = 0
        print(f"Program yüklendi. Toplam {len(machine_code)} komut.")

    def run_single_cycle(self):
        if not self.is_running:
            return False

        # SONSUZ DÖNGÜ TESPİTİ: Aynı PC'de çok fazla cycle geçiriyorsak
        if self.pc == self.last_pc:
            self.same_pc_count += 1
            if self.same_pc_count >= self.max_cycles_same_pc:
                print(f"\n>>> Sonsuz Döngü Tespit Edildi! PC={self.pc} adresinde {self.same_pc_count} cycle geçirildi. <<<")
                self.is_running = False
                return False
        else:
            self.last_pc = self.pc
            self.same_pc_count = 1

        # Program bitmiş mi kontrol et
        if self.is_program_finished():
            print(f"\n>>> Program Bitti! (Cycle {self.clock_cycle}) <<<")
            self.is_running = False
            return False

        self.clock_cycle += 1
        print(f"\n>>> Cycle {self.clock_cycle} Başlıyor <<<")

        # Bayrakları sıfırla (Her cycle başında temiz sayfa, stall/flush kararı aşağıda verilir)
        self.flush_pipeline = False
        self.stall_pipeline = False

        # Aşamaları çalıştır
        self.stage_write_back()
        self.stage_memory()
        self.stage_execute()  # Branch varsa flush bayrağını kaldırır
        self.stage_decode()  # Hazard varsa stall bayrağını kaldırır
        self.stage_fetch()  # Stall/Flush durumuna göre PC günceller

        self.update_pipeline_registers()
        return True

    def update_pipeline_registers(self):
        # Eğer Stall varsa, IF ve ID registerlarını GÜNCELLEME (Olduğu gibi kalsın)
        if not self.stall_pipeline:
            self.if_id = self.if_id_next.copy()

        # Stall olsa bile EX aşamasına 0 (NOP) gitmeli (stage_decode bunu halleder)
        # Flush varsa zaten temizlenmiştir.
        self.id_ex = self.id_ex_next.copy()
        self.ex_mem = self.ex_mem_next.copy()
        self.mem_wb = self.mem_wb_next.copy()

    def stage_fetch(self):
        """1. IF: Komut Getir"""
        # Eğer Stall varsa, PC artmamalı! Aynı komutu tekrar denemeliyiz.
        if self.stall_pipeline:
            return

        if self.pc >= len(self.instruction_memory):
            current_inst = 0
        else:
            current_inst = int(self.instruction_memory[self.pc], 2)

        self.if_id_next["PC"] = self.pc + 1
        self.if_id_next["Inst"] = current_inst
        self.pc += 1

    def stage_decode(self):
        """2. ID: Komut Çöz ve Hazard Detection"""

        # 1. Flush Kontrolü (Branch/Jump olduysa iptal et)
        if self.flush_pipeline:
            self.id_ex_next = {k: 0 for k in self.id_ex}
            return

        inst = self.if_id["Inst"]
        pc_val = self.if_id["PC"]

        if inst == 0:
            self.id_ex_next = {k: 0 for k in self.id_ex}
            return

        opcode = (inst >> 13) & 0x07
        rd_field = (inst >> 10) & 0x07
        rs_field = (inst >> 7) & 0x07
        rt_field = (inst >> 4) & 0x07

        # --- HAZARD DETECTION UNIT (TEHLİKE BİRİMİ) ---
        # Şu anki komutun ihtiyaç duyduğu kaynak registerları bulalım
        uses_rs = False
        uses_rt = False  # Kaynak olarak kullanıyor mu?

        id_rs = 0
        id_rt = 0

        # R-Type
        if opcode == isa.OPCODES["R_TYPE"]:
            uses_rs = True
            id_rs = (inst >> 7) & 0x07
            # jr hariç hepsi rt kullanır (jr sadece rs kullanır)
            if (inst & 0x0F) != isa.FUNCT_CODES["jr"]:
                uses_rt = True
                id_rt = (inst >> 4) & 0x07
            else:  # JR özel durum
                id_rs = (inst >> 7) & 0x07  # Düzeltilmiş JR Rs okuma

        # I-Type
        elif opcode in [
            isa.OPCODES["addi"],
            isa.OPCODES["lw"],
            isa.OPCODES["sw"],
            isa.OPCODES["beq"],
            isa.OPCODES["bne"],
        ]:
            id_rs = (inst >> 10) & 0x07
            uses_rs = True

            if (
                opcode == isa.OPCODES["sw"]
                or opcode == isa.OPCODES["beq"]
                or opcode == isa.OPCODES["bne"]
            ):
                id_rt = (inst >> 7) & 0x07
                uses_rt = True
            # addi ve lw için Rt hedef registerdır, kaynak değil. uses_rt = False kalır.

        # Önceki komut (Şu an EX aşamasında olan) LW mi?
        ex_is_load = self.id_ex["MemRead"] == 1
        ex_rt = self.id_ex["Rt"]  # LW'nin hedefi Rt'dir

        # Stall Şartı: Eğer EX'teki komut Load ise VE (bizim Rs veya Rt ile çakışıyorsa)
        if ex_is_load and ex_rt != 0:
            if (uses_rs and id_rs == ex_rt) or (uses_rt and id_rt == ex_rt):
                print(
                    f"  [HAZARD] Load-Use Hazard Tespit Edildi! (Load Hedef: R{ex_rt}) -> STALL"
                )
                self.stall_pipeline = True
                # Pipeline'a NOP (Baloncuk) sokuyoruz
                self.id_ex_next = {k: 0 for k in self.id_ex}
                return  # Decode işlemini durdur, stall yap

        # --- NORMAL DECODE İŞLEMİ (Hazard Yoksa Devam) ---
        funct = inst & 0x0F
        imm7 = inst & 0x7F
        addr13 = inst & 0x1FFF

        signals = {
            "RegWrite": 0,
            "MemtoReg": 0,
            "MemRead": 0,
            "MemWrite": 0,
            "ALUSrc": 0,
            "RegDst": 0,
            "ALUOp": 0,
            "Branch": 0,
            "Jump": 0,
        }

        read_reg1, read_reg2 = 0, 0
        write_reg_rt, write_reg_rd = 0, 0
        val_imm = 0

        # --- R-Tipi ---
        if opcode == isa.OPCODES["R_TYPE"]:
            signals["RegWrite"] = 1
            signals["RegDst"] = 1
            signals["ALUOp"] = 0b10

            if funct == isa.FUNCT_CODES["jr"]:
                signals["Jump"] = 2
                signals["RegWrite"] = 0
                read_reg1 = (inst >> 7) & 0x07  # Rs
                id_rs = read_reg1
            else:
                read_reg1 = (inst >> 7) & 0x07
                read_reg2 = (inst >> 4) & 0x07
                write_reg_rd = (inst >> 10) & 0x07
                id_rs = read_reg1
                id_rt = read_reg2

        # --- I-Tipi ---
        elif opcode in [
            isa.OPCODES["addi"],
            isa.OPCODES["lw"],
            isa.OPCODES["sw"],
            isa.OPCODES["beq"],
            isa.OPCODES["bne"],
        ]:
            val_imm = imm7
            if val_imm & 0x40:
                val_imm |= 0xFF80

            if opcode == isa.OPCODES["addi"]:
                signals["RegWrite"] = 1
                signals["ALUSrc"] = 1
                read_reg1 = (inst >> 10) & 0x07
                write_reg_rt = (inst >> 7) & 0x07
                id_rs = read_reg1

            elif opcode == isa.OPCODES["lw"]:
                signals["RegWrite"] = 1
                signals["ALUSrc"] = 1
                signals["MemRead"] = 1
                signals["MemtoReg"] = 1
                read_reg1 = (inst >> 10) & 0x07
                write_reg_rt = (inst >> 7) & 0x07
                id_rs = read_reg1

            elif opcode == isa.OPCODES["sw"]:
                signals["MemWrite"] = 1
                signals["ALUSrc"] = 1
                read_reg1 = (inst >> 10) & 0x07
                read_reg2 = (inst >> 7) & 0x07
                id_rs = read_reg1
                id_rt = read_reg2

            elif opcode in [isa.OPCODES["beq"], isa.OPCODES["bne"]]:
                signals["Branch"] = 1 if opcode == isa.OPCODES["beq"] else 2
                signals["ALUOp"] = 0b01
                read_reg1 = (inst >> 10) & 0x07
                read_reg2 = (inst >> 7) & 0x07
                id_rs = read_reg1
                id_rt = read_reg2

        # --- J-Tipi ---
        elif opcode in [isa.OPCODES["j"], isa.OPCODES["jal"]]:
            signals["Jump"] = 1
            if opcode == isa.OPCODES["jal"]:
                signals["RegWrite"] = 1
                signals["RegDst"] = 2
            val_imm = addr13

        data1 = self.registers.read(read_reg1)
        data2 = self.registers.read(read_reg2)

        for sig in signals:
            self.id_ex_next[sig] = signals[sig]
        self.id_ex_next["PC"] = pc_val
        self.id_ex_next["ReadData1"] = data1
        self.id_ex_next["ReadData2"] = data2
        self.id_ex_next["Imm"] = val_imm
        self.id_ex_next["Opcode"] = opcode
        self.id_ex_next["Funct"] = funct
        self.id_ex_next["Rs"] = id_rs

        self.id_ex_next["Rt"] = id_rt
        if opcode in [isa.OPCODES["addi"], isa.OPCODES["lw"]]:
            self.id_ex_next["Rt"] = write_reg_rt

        self.id_ex_next["Rd"] = write_reg_rd

    def stage_execute(self):
        """3. EX: ALU ve Branch Logic"""
        d = self.id_ex
        alu_in1 = d["ReadData1"]
        val_rt = d["ReadData2"]

        # Forwarding
        if (
            self.ex_mem["RegWrite"]
            and self.ex_mem["WriteReg"] != 0
            and self.ex_mem["WriteReg"] == d["Rs"]
        ):
            alu_in1 = self.ex_mem["ALUResult"]
            print(f"  [EX] Forwarding (EX->EX): R{d['Rs']} -> {alu_in1}")
        elif (
            self.mem_wb["RegWrite"]
            and self.mem_wb["WriteReg"] != 0
            and self.mem_wb["WriteReg"] == d["Rs"]
        ):
            alu_in1 = (
                self.mem_wb["ReadData"]
                if self.mem_wb["MemtoReg"]
                else self.mem_wb["ALUResult"]
            )
            print(f"  [EX] Forwarding (MEM->EX): R{d['Rs']} -> {alu_in1}")

        if (
            self.ex_mem["RegWrite"]
            and self.ex_mem["WriteReg"] != 0
            and self.ex_mem["WriteReg"] == d["Rt"]
        ):
            val_rt = self.ex_mem["ALUResult"]
            print(f"  [EX] Forwarding (EX->EX): R{d['Rt']} -> {val_rt}")
        elif (
            self.mem_wb["RegWrite"]
            and self.mem_wb["WriteReg"] != 0
            and self.mem_wb["WriteReg"] == d["Rt"]
        ):
            val_rt = (
                self.mem_wb["ReadData"]
                if self.mem_wb["MemtoReg"]
                else self.mem_wb["ALUResult"]
            )
            print(f"  [EX] Forwarding (MEM->EX): R{d['Rt']} -> {val_rt}")

        alu_in2 = d["Imm"] if d["ALUSrc"] else val_rt

        # ALU
        result = 0
        if d["Opcode"] == isa.OPCODES["R_TYPE"]:
            f = d["Funct"]
            if f == isa.FUNCT_CODES["add"]:
                result = alu_in1 + alu_in2
            elif f == isa.FUNCT_CODES["sub"]:
                result = alu_in1 - alu_in2
            elif f == isa.FUNCT_CODES["and"]:
                result = alu_in1 & alu_in2
            elif f == isa.FUNCT_CODES["or"]:
                result = alu_in1 | alu_in2
            elif f == isa.FUNCT_CODES["slt"]:
                result = 1 if alu_in1 < alu_in2 else 0
            elif f == isa.FUNCT_CODES["sll"]:
                # Shift komutlarında rt alanı shift amount'u tutuyor (register değeri değil)
                shift_amount = d["Rt"]  # Rt alanı direkt shift amount
                result = alu_in1 << shift_amount
            elif f == isa.FUNCT_CODES["srl"]:
                # Shift komutlarında rt alanı shift amount'u tutuyor (register değeri değil)
                shift_amount = d["Rt"]  # Rt alanı direkt shift amount
                result = alu_in1 >> shift_amount
        elif d["Opcode"] == isa.OPCODES["addi"]:
            result = alu_in1 + alu_in2
        elif d["Opcode"] in [isa.OPCODES["lw"], isa.OPCODES["sw"]]:
            result = alu_in1 + alu_in2
        elif d["Opcode"] in [isa.OPCODES["beq"], isa.OPCODES["bne"]]:
            result = alu_in1 - alu_in2

        # Branch / Jump
        branch_taken = False
        target_pc = 0

        if d["Branch"] == 1 and result == 0:  # beq: eşitse branch
            # d["PC"] ID aşamasındaki PC (branch komutunun bir sonraki komutunun adresi)
            # d["Imm"] PC-relative offset (sign extended)
            target_pc = (d["PC"] + d["Imm"]) & 0xFFFF  # 16-bit'e sınırla
            branch_taken = True
            print(f"  [EX] BEQ: R{d['Rs']}==R{d['Rt']}, Branch taken! Target PC: {target_pc}")
        elif d["Branch"] == 2 and result != 0:  # bne: eşit değilse branch
            # d["PC"] ID aşamasındaki PC (branch komutunun bir sonraki komutunun adresi)
            # d["Imm"] PC-relative offset (sign extended)
            target_pc = (d["PC"] + d["Imm"]) & 0xFFFF  # 16-bit'e sınırla
            branch_taken = True
            print(f"  [EX] BNE: R{d['Rs']}!=R{d['Rt']}, Branch taken! Target PC: {target_pc}")
        elif d["Branch"] != 0:
            print(f"  [EX] Branch NOT taken")
        elif d.get("Jump", 0) == 1:
            target_pc = d["Imm"]
            branch_taken = True
            if d["Opcode"] == isa.OPCODES["jal"]:
                result = d["PC"]
        elif d.get("Jump", 0) == 2:
            target_pc = alu_in1
            branch_taken = True

        if branch_taken:
            print(f"  [EX] Branch/Jump Alındı! Yeni PC: {target_pc}")
            self.pc = target_pc  # target_pc zaten 16-bit'e sınırlandı
            self.flush_pipeline = True  # Flush sinyali

        write_reg_idx = 0
        if d.get("Jump", 0) == 1 and d["Opcode"] == isa.OPCODES["jal"]:
            write_reg_idx = 7
        elif d["RegDst"] == 1:
            write_reg_idx = d["Rd"]
        else:
            write_reg_idx = d["Rt"]

        self.ex_mem_next["RegWrite"] = d["RegWrite"]
        self.ex_mem_next["MemtoReg"] = d["MemtoReg"]
        self.ex_mem_next["MemRead"] = d["MemRead"]
        self.ex_mem_next["MemWrite"] = d["MemWrite"]
        self.ex_mem_next["ALUResult"] = result
        self.ex_mem_next["WriteData"] = val_rt
        self.ex_mem_next["WriteReg"] = write_reg_idx

    def stage_memory(self):
        d = self.ex_mem
        read_data = 0
        if d["MemRead"] == 1:
            read_data = self.data_memory.read_word(d["ALUResult"])
        if d["MemWrite"] == 1:
            self.data_memory.write_word(d["ALUResult"], d["WriteData"])
            print(
                f"  [MEM] Belleğe Yazıldı: Adres {d['ALUResult']} -> Değer {d['WriteData']}"
            )
        self.mem_wb_next["RegWrite"] = d["RegWrite"]
        self.mem_wb_next["MemtoReg"] = d["MemtoReg"]
        self.mem_wb_next["ReadData"] = read_data
        self.mem_wb_next["ALUResult"] = d["ALUResult"]
        self.mem_wb_next["WriteReg"] = d["WriteReg"]

    def is_program_finished(self):
        """Program bitmiş mi kontrol et - Tüm pipeline aşamaları boş (NOP) olmalı"""
        
        # IF aşaması boş mu? (Hem mevcut hem de bir sonraki cycle'ın IF'i)
        if self.if_id["Inst"] != 0:
            return False
        if self.if_id_next["Inst"] != 0:
            return False
        
        # ID aşaması boş mu? (Herhangi bir aktif komut var mı?)
        # Opcode 0 ise R-Type olabilir, o zaman Funct kontrolü yap
        if self.id_ex["Opcode"] != 0:
            return False
        # R-Type komutlar için (Opcode=0) Funct kontrolü - NOP için 0 olmalı
        # Basitçe: Eğer Opcode=0 ve herhangi bir kontrol sinyali aktifse komut var demektir
        if (self.id_ex["RegWrite"] != 0 or self.id_ex["MemRead"] != 0 or 
            self.id_ex["MemWrite"] != 0 or self.id_ex["Branch"] != 0 or 
            self.id_ex["Jump"] != 0):
            return False
        
        # EX aşaması boş mu? (MEM'de işlem varsa devam ediyor demektir)
        if self.ex_mem["RegWrite"] != 0 or self.ex_mem["MemRead"] != 0 or self.ex_mem["MemWrite"] != 0:
            return False
        
        # WB aşaması boş mu?
        if self.mem_wb["RegWrite"] != 0:
            return False
        
        # PC program sınırlarını aşmış mı VEYA geçersiz bir adreste mi?
        # PC geçersiz bir adreste ise (çok büyük veya negatif) program bitmiş sayılır
        if 0 <= self.pc < len(self.instruction_memory):
            return False
        
        return True

    def stage_write_back(self):
        d = self.mem_wb
        if d["RegWrite"] == 1:
            write_val = d["ReadData"] if d["MemtoReg"] == 1 else d["ALUResult"]
            self.registers.write(d["WriteReg"], write_val)
            print(f"  [WB] Register R{d['WriteReg']} Yazıldı: {write_val}")
