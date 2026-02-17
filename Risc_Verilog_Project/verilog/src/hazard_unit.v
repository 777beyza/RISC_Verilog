// src/hazard_unit.v
`include "defines.v"

module hazard_unit (
    // --- STALL İÇİN GİRİŞLER ---
    input  wire [2:0] rs_id,       // Decode aşamasındaki Rs
    input  wire [2:0] rt_id,       // Decode aşamasındaki Rt
    input  wire       id_ex_mem_read, // EX aşamasındaki komut Load mı?
    input  wire [2:0] id_ex_rt,    // EX aşamasındaki hedef Register

    // --- FORWARDING İÇİN GİRİŞLER ---
    input  wire [2:0] rs_ex,       // Execute aşamasındaki Rs
    input  wire [2:0] rt_ex,       // Execute aşamasındaki Rt
    input  wire [2:0] ex_mem_rd,   // Memory aşamasındaki hedef (Rd/Rt)
    input  wire       ex_mem_reg_write, // Memory aşamasında yazma var mı?
    input  wire [2:0] mem_wb_rd,   // WB aşamasındaki hedef
    input  wire       mem_wb_reg_write, // WB aşamasında yazma var mı?

    // --- ÇIKIŞLAR ---
    output reg        stall,       // 1 ise: PC'yi ve IF/ID'yi dondur
    output reg [1:0]  forward_a,   // ALU Giriş A için MUX seçimi (00:Normal, 10:EX, 01:MEM)
    output reg [1:0]  forward_b    // ALU Giriş B için MUX seçimi
);

    // --- 1. LOAD-USE HAZARD DETECTION (STALL) ---
    always @(*) begin
        stall = 0; // Varsayılan: Stall yok
        
        // Eğer EX aşamasındaki komut LW ise VE
        // Decode aşamasındaki Rs veya Rt, LW'nin hedefiyle çakışıyorsa -> STALL
        if (id_ex_mem_read && ((id_ex_rt == rs_id) || (id_ex_rt == rt_id))) begin
            stall = 1;
        end
    end

    // --- 2. FORWARDING UNIT ---
    always @(*) begin
        // --- Forward A (Rs) ---
        forward_a = 2'b00; // Varsayılan: Register'dan gelen (ID/EX)
        
        // EX -> EX Forwarding (En taze veri)
        if (ex_mem_reg_write && (ex_mem_rd != 0) && (ex_mem_rd == rs_ex)) begin
            forward_a = 2'b10;
        end
        // MEM -> EX Forwarding (Daha eski veri)
        else if (mem_wb_reg_write && (mem_wb_rd != 0) && (mem_wb_rd == rs_ex)) begin
            forward_a = 2'b01;
        end

        // --- Forward B (Rt) ---
        forward_b = 2'b00; // Varsayılan
        
        // EX -> EX Forwarding
        if (ex_mem_reg_write && (ex_mem_rd != 0) && (ex_mem_rd == rt_ex)) begin
            forward_b = 2'b10;
        end
        // MEM -> EX Forwarding
        else if (mem_wb_reg_write && (mem_wb_rd != 0) && (mem_wb_rd == rt_ex)) begin
            forward_b = 2'b01;
        end
    end

endmodule