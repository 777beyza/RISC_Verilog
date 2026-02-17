// src/register_file.v
module register_file (
    input  wire        clk,
    input  wire        rst,         // Reset sinyali
    input  wire        we,          // Write Enable (Yazma izni - WB aşamasından)
    input  wire [2:0]  read_addr1,  // Rs Adresi
    input  wire [2:0]  read_addr2,  // Rt Adresi
    input  wire [2:0]  write_addr,  // Rd veya Rt Adresi (Hedef)
    input  wire [15:0] write_data,  // Yazılacak Veri
    output wire [15:0] read_data1,  // Rs Verisi
    output wire [15:0] read_data2   // Rt Verisi
);

    // 8 adet 16-bit register
    reg [15:0] registers [0:7];
    integer i;

    // --- OKUMA İŞLEMİ (Asenkron) ---
    // R0 her zaman 0 döner.
    assign read_data1 = (read_addr1 == 3'b000) ? 16'b0 : registers[read_addr1];
    assign read_data2 = (read_addr2 == 3'b000) ? 16'b0 : registers[read_addr2];

    // --- YAZMA İŞLEMİ (Senkron - Clock ile) ---
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            // Reset gelirse hepsini sıfırla
            for (i = 0; i < 8; i = i + 1) begin
                registers[i] <= 16'b0;
            end
        end else if (we && write_addr != 3'b000) begin
            // Yazma izni varsa VE hedef R0 değilse yaz
            registers[write_addr] <= write_data;
        end
    end
    
// --- GTKWave İÇİN GÖZLEM PENCERESİ ---
    // Bu kablolar simülasyonda R1, R2 ve R3'ü görmemizi sağlar.
    wire [15:0] r1_view = registers[1];
    wire [15:0] r2_view = registers[2];
    wire [15:0] r3_view = registers[3];

endmodule