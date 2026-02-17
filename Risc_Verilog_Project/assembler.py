# assembler.py
import isa


def assemble(file_path):
    with open(file_path, "r") as f:
        lines = f.readlines()

    # Temizlik: Boşlukları ve yorumları temizle
    clean_lines = []
    for line in lines:
        line = line.split("#")[0].strip()  # Yorumları at
        if line:
            clean_lines.append(line)

    # --- 1. GEÇİŞ (First Pass): Etiketleri (Labels) Bul ---
    labels = {}
    instruction_address = 0
    instructions_only = []

    for line in clean_lines:
        if line.endswith(":"):  # Bu bir etiket (Örn: "Dongu:")
            label_name = line[:-1]
            labels[label_name] = instruction_address
        else:
            instructions_only.append(line)
            instruction_address += 1  # Her komut 1 adres (word) kaplar

    # --- 2. GEÇİŞ (Second Pass): Kod Üretimi ---
    machine_code = []
    pc = 0

    for line in instructions_only:
        parts = line.replace(",", " ").split()  # Virgülleri boşluk yap ve böl
        cmd = parts[0]

        binary_instruction = ""

        # --- R-Tipi İşlemler ---
        if cmd in isa.FUNCT_CODES:  # add, sub, and, etc.
            opcode = isa.OPCODES["R_TYPE"]
            rd = isa.REGISTERS[parts[1]]

            # 'jr' tek parametre alır: jr R1
            if cmd == "jr":
                rs = isa.REGISTERS[parts[1]]
                rt = 0
                rd = 0  # jr için rd kullanılmaz
            # Kaydırma komutları: sll R2, R1, 2 (rd, rs, shamt)
            # Format: sll rd, rs, shamt -> rd = rs << shamt
            elif cmd in ["sll", "srl"]:
                rd = isa.REGISTERS[parts[1]]  # Hedef register
                rs = isa.REGISTERS[parts[2]]  # Kaynak register
                # Shift amount sayı olarak parse edilmeli
                try:
                    shamt = int(parts[3])  # Shift amount (sayı)
                    rt = shamt & 0x07  # 3 bit'e sınırla (0-7)
                except (ValueError, IndexError):
                    raise ValueError(f"'{cmd}' komutu için geçersiz shift amount: {parts[3] if len(parts) > 3 else 'eksik'}")
            # Standart R-tipi: add R1, R2, R3 (rd, rs, rt)
            else:
                rs = isa.REGISTERS[parts[2]]
                rt = (
                    isa.REGISTERS[parts[3]] if len(parts) > 3 else 0
                )

            funct = isa.FUNCT_CODES[cmd]

            # Format: Opcode(3) + rd(3) + rs(3) + rt(3) + Funct(4) -> 16 bit
            val = (opcode << 13) | (rd << 10) | (rs << 7) | (rt << 4) | funct
            binary_instruction = format(val, "016b")

        # --- I-Tipi İşlemler ---
        elif cmd in ["addi", "lw", "sw", "beq", "bne"]:
            opcode = isa.OPCODES[cmd]

            if cmd in ["lw", "sw"]:  # Örn: lw R1, 10(R2) formatı
                rt = isa.REGISTERS[parts[1]]
                offset_part = parts[2].split("(")
                imm = int(offset_part[0])
                rs = isa.REGISTERS[offset_part[1][:-1]]  # "R2)" -> "R2"
            elif cmd in ["beq", "bne"]:  # beq R1, R2, Etiket
                rs = isa.REGISTERS[parts[1]]
                rt = isa.REGISTERS[parts[2]]
                label = parts[3]
                target_addr = labels[label]
                imm = target_addr - (pc + 1)  # PC-Relative adresleme
            else:  # addi R1, R2, 10
                rt = isa.REGISTERS[parts[1]]  # I-tipinde hedef rt'dir genelde
                rs = isa.REGISTERS[parts[2]]
                imm = int(parts[3])

            # 7-bit Signed Immediate Maskeleme
            # 7-bit signed aralığı: -64 (0x40) to 63 (0x3F)
            # Negatif sayıları two's complement olarak kodla
            if imm < 0:
                # Negatif sayı için: 128 + imm (mod 128) -> two's complement
                imm = (128 + imm) & 0x7F
            else:
                imm = imm & 0x7F  # Pozitif sayı için sadece 7 bit'e sınırla

            # Format: Opcode(3) + rs(3) + rt(3) + Imm(7)
            val = (opcode << 13) | (rs << 10) | (rt << 7) | imm
            binary_instruction = format(val, "016b")

        # --- J-Tipi İşlemler ---
        elif cmd in ["j", "jal"]:
            opcode = isa.OPCODES[cmd]
            target = labels[parts[1]]

            # Format: Opcode(3) + Address(13)
            val = (opcode << 13) | (target & 0x1FFF)
            binary_instruction = format(val, "016b")

        machine_code.append(binary_instruction)
        pc += 1

    return machine_code
