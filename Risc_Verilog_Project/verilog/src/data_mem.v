// src/data_mem.v
module data_mem (
    input  wire        clk,
    input  wire        mem_write,   // Yazma izni
    input  wire        mem_read,    // Okuma izni
    input  wire [15:0] address,     // Hangi adres?
    input  wire [15:0] write_data,  // Ne yazılacak?
    output wire [15:0] read_data    // Okunan veri
);

    // 256 satırlık veri belleği (512 byte = 256 word)
    reg [15:0] memory [0:255];

    // Adres sınır kontrolü (word adresi olarak, byte adresi değil)
    wire [7:0] word_addr = address[8:1]; // Byte adresini word adresine çevir
    
    // Okuma İşlemi (MemRead aktifse oku, değilse 0 ver)
    assign read_data = (mem_read && word_addr < 256) ? memory[word_addr] : 16'b0;

    // Yazma İşlemi
    always @(posedge clk) begin
        if (mem_write && word_addr < 256) begin
            memory[word_addr] <= write_data;
        end
    end

endmodule