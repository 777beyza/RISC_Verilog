`include "defines.v"

module processor (
    input wire clk,
    input wire rst,
    // Debug/Gözlem için dışarıya sinyaller
    output wire [15:0] pc_out,
    output wire [15:0] alu_result_out
);

    // ========================================================================
    // 1. FETCH STAGE (IF) DEĞİŞKENLERİ
    // ========================================================================
    reg  [15:0] pc;
    wire [15:0] pc_next, pc_plus_1;
    wire [15:0] instr;
    
    // --- PIPELINE REGISTER: IF/ID ---
    reg [15:0] if_id_pc;
    reg [15:0] if_id_instr;

    // ========================================================================
    // 2. DECODE STAGE (ID) DEĞİŞKENLERİ
    // ========================================================================
    wire [2:0]  opcode = if_id_instr[15:13];
    wire [3:0]  funct  = if_id_instr[3:0];
    
    // --- Adres Çözümleme (ISA Uyumlu) ---
    // R-Type: Op(15:13) | Rd(12:10) | Rs(9:7) | Rt(6:4) | Funct(3:0)
    // I-Type: Op(15:13) | Rs(12:10) | Rt(9:7) | Imm(6:0)
    
    wire [2:0] rs_addr_id;
    wire [2:0] rt_addr_id;
    wire [2:0] rd_addr_id; 
    
    // Rs Seçimi: R-Type ise [9:7], I-Type ise [12:10]
    assign rs_addr_id = (opcode == `OP_R_TYPE) ? if_id_instr[9:7] : if_id_instr[12:10];
    
    // Rt Seçimi: R-Type ise [6:4], I-Type ise [9:7]
    assign rt_addr_id = (opcode == `OP_R_TYPE) ? if_id_instr[6:4] : if_id_instr[9:7];
    
    // Rd (Sadece R-Type için hedef)
    assign rd_addr_id = if_id_instr[12:10];

    // Immediate Genişletme (7 bit -> 16 bit Signed)
    wire [15:0] imm_ext;
    assign imm_ext = {{9{if_id_instr[6]}}, if_id_instr[6:0]};
    
    // Jump Adresi (13 bit -> 16 bit)
    wire [15:0] jump_target = {3'b000, if_id_instr[12:0]};

    wire [15:0] read_data1, read_data2;
    
    // Control Unit Sinyalleri
    wire cu_reg_dst, cu_alu_src, cu_mem_to_reg, cu_reg_write;
    wire cu_mem_read, cu_mem_write, cu_branch, cu_branch_ne, cu_jump, cu_jr;
    wire [3:0] cu_alu_ctrl;

    // Hazard Unit Sinyalleri
    wire stall, flush;
    wire [1:0] forward_a, forward_b;

    // --- PIPELINE REGISTER: ID/EX ---
    reg [15:0] id_ex_pc;
    reg [15:0] id_ex_r1, id_ex_r2;
    reg [15:0] id_ex_imm;
    reg [2:0]  id_ex_rs, id_ex_rt, id_ex_rd;
    // Kontrol Sinyalleri
    reg id_ex_reg_dst, id_ex_alu_src, id_ex_mem_to_reg, id_ex_reg_write;
    reg id_ex_mem_read, id_ex_mem_write, id_ex_branch, id_ex_branch_ne, id_ex_jump;
    reg [3:0] id_ex_alu_ctrl;
    reg [2:0] id_ex_opcode; 

    // ========================================================================
    // 3. EXECUTE STAGE (EX) DEĞİŞKENLERİ
    // ========================================================================
    // DÜZELTME: reg yerine wire yapıldı
    wire [15:0] alu_in_a, alu_in_b; 
    wire [15:0] alu_result;
    wire        alu_zero;
    
    // Forwarding MUX Sonuçları
    reg [15:0] fwd_result_a, fwd_result_b;
    
    // Hedef Register Belirleme (Rd mi Rt mi?)
    wire [2:0] write_reg_ex;
    assign write_reg_ex = (id_ex_jump && id_ex_opcode == `OP_JAL) ? 3'd7 : // JAL -> R7
                          (id_ex_reg_dst) ? id_ex_rd : id_ex_rt;

    // --- PIPELINE REGISTER: EX/MEM ---
    reg [15:0] ex_mem_alu_res;
    reg [15:0] ex_mem_write_data;
    reg [2:0]  ex_mem_write_reg;
    reg ex_mem_reg_write, ex_mem_mem_to_reg, ex_mem_mem_read, ex_mem_mem_write;
    reg ex_mem_branch, ex_mem_branch_ne, ex_mem_zero;
    reg [15:0] ex_mem_pc_branch_target; 

    // ========================================================================
    // 4. MEMORY STAGE (MEM) DEĞİŞKENLERİ
    // ========================================================================
    wire [15:0] mem_read_data;
    
    // Branch Kararı 
    wire pcsrc;
    assign pcsrc = (ex_mem_branch & ex_mem_zero) | (ex_mem_branch_ne & ~ex_mem_zero);

    // --- PIPELINE REGISTER: MEM/WB ---
    reg [15:0] mem_wb_read_data;
    reg [15:0] mem_wb_alu_res;
    reg [2:0]  mem_wb_write_reg;
    reg mem_wb_reg_write, mem_wb_mem_to_reg;

    // ========================================================================
    // 5. WRITE BACK STAGE (WB) DEĞİŞKENLERİ
    // ========================================================================
    wire [15:0] result_wb;
    assign result_wb = (mem_wb_mem_to_reg) ? mem_wb_read_data : mem_wb_alu_res;


    // ========================================================================
    // LOGIC & CONNECTIONS
    // ========================================================================

    // --- PC LOGIC ---
    assign pc_plus_1 = pc + 1;
    
    // JR için register-based jump target
    // JR komutu EX aşamasında işlenir, bu yüzden EX aşamasındaki register değerini kullanırız
    // Forwarding ile güncellenmiş değer kullanılır
    wire jr_taken;
    wire [15:0] jr_target;
    assign jr_taken = (id_ex_jump && id_ex_opcode == `OP_R_TYPE && id_ex_alu_ctrl == `FUNCT_JR);
    assign jr_target = fwd_result_a; // JR için Rs register değeri (forwarding ile güncellenmiş)
    
    // PC MUX: Branch mi, JR mı, Jump mı (ID'den gelir), yoksa PC+1 mi?
    assign pc_next = (pcsrc) ? ex_mem_pc_branch_target : 
                     (jr_taken) ? jr_target :
                     (cu_jump && !cu_jr) ? jump_target : 
                     pc_plus_1;

    always @(posedge clk or posedge rst) begin
        if (rst) pc <= 0;
        else if (!stall) pc <= pc_next;
    end
    assign pc_out = pc;

    // --- INSTRUCTION MEMORY ---
    instr_mem imem (.pc(pc), .instruction(instr));

    // --- IF/ID REGISTER ---
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            if_id_pc <= 0; if_id_instr <= 0;
        end else if (!stall) begin
            // Branch/Jump/JR varsa Flush
            if (pcsrc || cu_jump || jr_taken) begin
                if_id_instr <= 0;
                if_id_pc <= 0;
            end else begin
                if_id_pc <= pc;
                if_id_instr <= instr;
            end
        end
    end

    // --- HAZARD UNIT ---
    hazard_unit hu (
        .rs_id(rs_addr_id), .rt_id(rt_addr_id),
        .id_ex_mem_read(id_ex_mem_read), .id_ex_rt(write_reg_ex),
        .rs_ex(id_ex_rs), .rt_ex(id_ex_rt),
        .ex_mem_rd(ex_mem_write_reg), .ex_mem_reg_write(ex_mem_reg_write),
        .mem_wb_rd(mem_wb_write_reg), .mem_wb_reg_write(mem_wb_reg_write),
        .stall(stall), .forward_a(forward_a), .forward_b(forward_b)
    );
    
    assign flush = pcsrc || cu_jump || jr_taken; 

    // --- CONTROL UNIT ---
    control_unit cu (
        .opcode(opcode), .funct(funct),
        .reg_dst(cu_reg_dst), .alu_src(cu_alu_src), .mem_to_reg(cu_mem_to_reg),
        .reg_write(cu_reg_write), .mem_read(cu_mem_read), .mem_write(cu_mem_write),
        .branch(cu_branch), .branch_ne(cu_branch_ne), .jump(cu_jump), .jr(cu_jr),
        .alu_control(cu_alu_ctrl)
    );

    // --- REGISTER FILE ---
    register_file rf (
        .clk(clk), .rst(rst),
        .we(mem_wb_reg_write),
        .read_addr1(rs_addr_id),
        .read_addr2(rt_addr_id),
        .write_addr(mem_wb_write_reg),
        .write_data(result_wb),
        .read_data1(read_data1), .read_data2(read_data2)
    );

    // --- ID/EX REGISTER ---
    // DÜZELTME: branch_ne ve diğer tüm sinyaller reset'e eklendi.
    always @(posedge clk or posedge rst) begin
        if (rst || stall || flush) begin
            id_ex_reg_write <= 0; id_ex_mem_write <= 0; 
            id_ex_branch <= 0; id_ex_branch_ne <= 0; 
            id_ex_jump <= 0; id_ex_mem_read <= 0; id_ex_mem_to_reg <= 0;
            id_ex_reg_dst <= 0; id_ex_alu_src <= 0;
            id_ex_alu_ctrl <= 0;
            
            id_ex_pc <= 0; id_ex_rs <= 0; id_ex_rt <= 0; id_ex_rd <= 0;
            id_ex_r1 <= 0; id_ex_r2 <= 0; id_ex_imm <= 0;
            id_ex_opcode <= 0;
        end else begin
            id_ex_pc <= if_id_pc;
            id_ex_r1 <= read_data1;
            id_ex_r2 <= read_data2;
            id_ex_imm <= imm_ext;
            id_ex_rs <= rs_addr_id;
            id_ex_rt <= rt_addr_id;
            id_ex_rd <= rd_addr_id;
            id_ex_opcode <= opcode;
            
            id_ex_reg_dst <= cu_reg_dst; id_ex_alu_src <= cu_alu_src;
            id_ex_mem_to_reg <= cu_mem_to_reg; id_ex_reg_write <= cu_reg_write;
            id_ex_mem_read <= cu_mem_read; id_ex_mem_write <= cu_mem_write;
            id_ex_branch <= cu_branch; id_ex_branch_ne <= cu_branch_ne;
            id_ex_jump <= cu_jump; id_ex_alu_ctrl <= cu_alu_ctrl;
        end
    end

    // --- EXECUTE STAGE ---
    
    // 1. Forwarding MUX A
    always @(*) begin
        case (forward_a)
            2'b00: fwd_result_a = id_ex_r1;
            2'b10: fwd_result_a = ex_mem_alu_res; // EX -> EX
            2'b01: fwd_result_a = result_wb;      // MEM -> EX
            default: fwd_result_a = id_ex_r1;
        endcase
    end
    
    // 2. Forwarding MUX B
    always @(*) begin
        case (forward_b)
            2'b00: fwd_result_b = id_ex_r2;
            2'b10: fwd_result_b = ex_mem_alu_res;
            2'b01: fwd_result_b = result_wb;
            default: fwd_result_b = id_ex_r2;
        endcase
    end

    // 3. ALU Source MUX
    assign alu_in_a = fwd_result_a;
    assign alu_in_b = (id_ex_alu_src) ? id_ex_imm : fwd_result_b;

    // ALU
    alu my_alu (
        .a(alu_in_a), .b(alu_in_b),
        .alu_control(id_ex_alu_ctrl),
        .result(alu_result), .zero(alu_zero)
    );
    assign alu_result_out = alu_result;

    // Branch Target Calculation
    wire [15:0] branch_target = id_ex_pc + 1 + id_ex_imm;

    // --- EX/MEM REGISTER ---
    // DÜZELTME: branch_ne ve zero reset'e eklendi.
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            ex_mem_reg_write <= 0; ex_mem_mem_write <= 0; 
            ex_mem_branch <= 0; ex_mem_branch_ne <= 0; 
            ex_mem_mem_read <= 0; ex_mem_mem_to_reg <= 0;
            ex_mem_zero <= 0; 
            ex_mem_pc_branch_target <= 0;
        end else begin
            ex_mem_alu_res <= alu_result;
            ex_mem_write_data <= fwd_result_b; 
            ex_mem_write_reg <= write_reg_ex;
            ex_mem_pc_branch_target <= branch_target;
            ex_mem_zero <= alu_zero;
            
            ex_mem_reg_write <= id_ex_reg_write; ex_mem_mem_to_reg <= id_ex_mem_to_reg;
            ex_mem_mem_read <= id_ex_mem_read; ex_mem_mem_write <= id_ex_mem_write;
            ex_mem_branch <= id_ex_branch; ex_mem_branch_ne <= id_ex_branch_ne;
        end
    end

    // --- MEMORY STAGE ---
    data_mem dmem (
        .clk(clk),
        .mem_write(ex_mem_mem_write),
        .mem_read(ex_mem_mem_read),
        .address(ex_mem_alu_res),
        .write_data(ex_mem_write_data),
        .read_data(mem_read_data)
    );

    // --- MEM/WB REGISTER ---
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            mem_wb_reg_write <= 0;
        end else begin
            mem_wb_read_data <= mem_read_data;
            mem_wb_alu_res <= ex_mem_alu_res;
            mem_wb_write_reg <= ex_mem_write_reg;
            mem_wb_reg_write <= ex_mem_reg_write;
            mem_wb_mem_to_reg <= ex_mem_mem_to_reg;
        end
    end

    // --- DEBUG AJANI ---
    // Simülasyon sırasında kritik değerleri terminale basar.
    always @(posedge clk) begin
        if (!rst) begin
             $display("DEBUG: Time=%0t | PC=%h | Stall=%b | Branch=%b | Jump=%b | NextPC=%h", 
                      $time, pc, stall, pcsrc, cu_jump, pc_next);
        end
    end

endmodule