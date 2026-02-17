# isa.py - İşlemci Mimarisi Sabitleri

# Komut Türleri (Opcode - 3 Bit)
# Dokümanınızdaki 3-bit Opcode tasarımına göre [cite: 14]
OPCODES = {
    "R_TYPE": 0b000,  # add, sub, and, or, slt, sll, srl, jr
    "addi": 0b001,
    "lw": 0b010,
    "sw": 0b011,
    "beq": 0b100,
    "bne": 0b101,
    "j": 0b110,
    "jal": 0b111,
}

# R-Tipi Fonksiyon Kodları (Funct - 4 Bit)
# Dokümanınızdaki [3:0] bitleri için [cite: 14]
FUNCT_CODES = {
    "add": 0b0000,
    "sub": 0b0001,
    "and": 0b0010,
    "or": 0b0011,
    "slt": 0b0100,
    "sll": 0b0101,
    "srl": 0b0110,
    "jr": 0b1000,  # jr için özel funct
}

# Register İsimlerinden Numaralara Dönüşüm Haritası
REGISTERS = {"R0": 0, "R1": 1, "R2": 2, "R3": 3, "R4": 4, "R5": 5, "R6": 6, "R7": 7}
