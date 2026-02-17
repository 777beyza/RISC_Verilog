// src/control_unit.v
`include "defines.v"

module control_unit (
    input  wire [2:0]  opcode,      // Komutun Opcode'u (Instruction[15:13])
    input  wire [3:0]  funct,       // R-Type için Funct (Instruction[3:0])
    
    // Çıkış Sinyalleri (Logisim devrenle aynı)
    output reg         reg_dst,     // 1: Rd, 0: Rt
    output reg         alu_src,     // 1: Imm, 0: Reg
    output reg         mem_to_reg,  // 1: Memory, 0: ALU
    output reg         reg_write,   // Register yazma izni
    output reg         mem_read,    // Bellek okuma izni
    output reg         mem_write,   // Bellek yazma izni
    output reg         branch,      // Eşitse Dallan (BEQ)
    output reg         branch_ne,   // Eşit Değilse Dallan (BNE)
    output reg         jump,        // Şartsız atlama (J/JAL)
    output reg         jr,          // Register-based jump (JR)
    output reg [3:0]   alu_control  // ALU'ya ne yapacağını söyleyen kod
);

    always @(*) begin
        // Varsayılan değerler (Önlem olarak hepsini sıfırla)
        reg_dst = 0; alu_src = 0; mem_to_reg = 0; reg_write = 0;
        mem_read = 0; mem_write = 0; branch = 0; branch_ne = 0; jump = 0; jr = 0;
        alu_control = `FUNCT_ADD; // Varsayılan toplama

        case (opcode)
            // --- R-TYPE (add, sub, and, or, slt) ---
            `OP_R_TYPE: begin
                reg_dst = 1;      // Hedef Rd
                reg_write = 1;    // Sonuç yazılacak
                alu_src = 0;      // 2. giriş Register'dan
                alu_control = funct; // İşlemi Funct belirler
                
                if (funct == `FUNCT_JR) begin
                     jump = 1;  // JR bir nevi jump'tır
                     jr = 1;    // JR özel işaretçisi (register-based jump)
                     reg_write = 0; // JR bir yere yazmaz
                     alu_src = 0; // Register kullanılacak
                end
            end

            // --- ADDI ---
            `OP_ADDI: begin
                reg_write = 1;
                alu_src = 1;      // 2. giriş Immediate
                alu_control = `FUNCT_ADD;
            end

            // --- LW (Load Word) ---
            `OP_LW: begin
                reg_write = 1;
                alu_src = 1;
                mem_read = 1;
                mem_to_reg = 1;   // Veri bellekten gelecek
                alu_control = `FUNCT_ADD; // Adres hesabı (Rs + Imm)
            end

            // --- SW (Store Word) ---
            `OP_SW: begin
                mem_write = 1;
                alu_src = 1;
                alu_control = `FUNCT_ADD; // Adres hesabı
            end

            // --- BEQ (Branch Equal) ---
            `OP_BEQ: begin
                branch = 1;
                alu_control = `FUNCT_SUB; // Karşılaştırma için çıkarma yapılır
            end
            
            // --- BNE (Branch Not Equal) ---
            `OP_BNE: begin
                branch_ne = 1;
                alu_control = `FUNCT_SUB;
            end

            // --- JUMP (J) ---
            `OP_J: begin
                jump = 1;
            end

            // --- JAL (Jump and Link) ---
            `OP_JAL: begin
                jump = 1;
                reg_write = 1; // R7'ye PC+1 yazılacak (Datapath'te halledilir)
            end
        endcase
    end
endmodule