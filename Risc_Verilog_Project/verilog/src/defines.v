// src/defines.v
// Python'daki isa.py dosyasındaki değerlerle birebir uyumludur.

// --- OPCODES (3-Bit) ---
`define OP_R_TYPE 3'b000
`define OP_ADDI   3'b001
`define OP_LW     3'b010
`define OP_SW     3'b011
`define OP_BEQ    3'b100
`define OP_BNE    3'b101
`define OP_J      3'b110
`define OP_JAL    3'b111

// --- ALU FUNCTION CODES (4-Bit) ---
// R-Type komutların "Funct" kısmı
`define FUNCT_ADD 4'b0000
`define FUNCT_SUB 4'b0001
`define FUNCT_AND 4'b0010
`define FUNCT_OR  4'b0011
`define FUNCT_SLT 4'b0100
`define FUNCT_SLL 4'b0101
`define FUNCT_SRL 4'b0110
`define FUNCT_JR  4'b1000