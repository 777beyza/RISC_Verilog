
module instr_mem (
    input  wire [15:0] pc,          
    output wire [15:0] instruction  
);


    reg [15:0] memory [0:255];
    integer i;

    initial begin
      
        for (i = 0; i < 256; i = i + 1) begin
            memory[i] = 16'b0;
        end

        
        $readmemb("program.mem", memory);
    end


    assign instruction = (pc < 256) ? memory[pc] : 16'b0;

endmodule