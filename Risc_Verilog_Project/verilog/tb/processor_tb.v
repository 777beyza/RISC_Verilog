`timescale 1ns / 1ps
`include "defines.v"

module processor_tb;

    // --- Sinyaller ---
    reg clk;
    reg rst;
    wire [15:0] pc_out;
    wire [15:0] alu_result;

    // --- İşlemciyi Masaya Yatır (Instantiate) ---
    processor dut (
        .clk(clk),
        .rst(rst),
        .pc_out(pc_out),
        .alu_result_out(alu_result)
    );

    // --- Saat (Clock) Üretimi ---
    // 10ns periyotlu saat sinyali (100 MHz gibi düşünebilirsin)
    always #5 clk = ~clk;

    // --- Test Senaryosu ---
    initial begin
        // 1. Simülasyon Çıktı Dosyasını Ayarla (GTKWave için)
        $dumpfile("sim/cpu_wave.vcd"); // Dalga formu dosyası
        $dumpvars(0, processor_tb);    // Bu modüldeki her şeyi kaydet

        // 2. Başlangıç Değerleri
        clk = 0;
        rst = 1; // Reset tuşuna basılı tut

        // 3. Reset'i Bırak
        #20;
        rst = 0;
        $display("--- Simülasyon Başladı ---");

        // 4. İşlemciyi İzle (Monitör)
        // Her clock vuruşunda önemli değerleri ekrana yaz
        $monitor("Time=%0t | PC=%h | Instr=%h | ALU_Res=%d | R1=%d | R2=%d | R3=%d", 
                 $time, 
                 dut.pc, 
                 dut.if_id_instr, 
                 dut.alu_result,
                 dut.rf.registers[1], // Registerların içine gizlice bakıyoruz
                 dut.rf.registers[2],
                 dut.rf.registers[3]);

        // 5. Belirli bir süre çalıştır ve bitir
        #500; // 500ns sonra dur
        $display("--- Simülasyon Bitti ---");
        $finish;
    end

endmodule