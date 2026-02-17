// src/alu.v
`include "defines.v"

module alu (
    input  wire [15:0] a,          // Giriş 1 (Genelde Rs)
    input  wire [15:0] b,          // Giriş 2 (Rt veya Immediate)
    input  wire [3:0]  alu_control,// Yapılacak işlem (Funct kodu)
    output reg  [15:0] result,     // Sonuç
    output wire        zero        // Sonuç 0 mı? (Branch için)
);

    // Zero Flag: Sonuç 0 ise 1 olur
    assign zero = (result == 16'b0);

    always @(*) begin
        case (alu_control)
            `FUNCT_ADD: result = a + b;
            `FUNCT_SUB: result = a - b;
            `FUNCT_AND: result = a & b;
            `FUNCT_OR:  result = a | b;
            
            // SLT: İşaretli karşılaştırma (R1 < R2 ise 1, değilse 0)
            `FUNCT_SLT: result = ($signed(a) < $signed(b)) ? 16'd1 : 16'd0;
            
            // Shift İşlemleri (SLL, SRL)
            // Not: Python kodunda b[3:0] shift miktarını tutar
            `FUNCT_SLL: result = a << b[3:0];
            `FUNCT_SRL: result = a >> b[3:0];
            
            default:    result = 16'b0;
        endcase
    end
endmodule