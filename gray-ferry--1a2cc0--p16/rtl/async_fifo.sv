// Educational dual-clock FIFO. AW is log2(depth) and must be at least one.
module async_fifo #(parameter AW=2) (
    input wire reset_n, wclk, rclk, put, take,
    input wire [15:0] data_in,
    output reg [15:0] data_out,
    output reg full, empty
);
    localparam [AW:0] TOP_TWO = (1 << AW) | (1 << (AW-1));
    reg [15:0] cells [0:(1<<AW)-1];
    reg [AW:0] wb, rb, wg, rg;
    reg [AW:0] r_to_w1, r_to_w2, w_to_r1, w_to_r2;
    wire writing = put && !full;
    wire reading = take && !empty;
    wire [AW:0] wnext = writing ? wb + 1'b1 : wb;
    wire [AW:0] rnext = reading ? rb + 1'b1 : rb;
    wire [AW:0] wg_next = wnext ^ (wnext >> 1);
    wire [AW:0] rg_next = rnext ^ (rnext >> 1);

    always @(posedge wclk or negedge reset_n)
        if (!reset_n) begin
            wb <= 0; wg <= 0; full <= 0;
            r_to_w1 <= 0; r_to_w2 <= 0;
        end else begin
            r_to_w1 <= rg;
            r_to_w2 <= r_to_w1;
            wb <= wnext;
            wg <= wg_next;
            full <= (wg_next == (r_to_w2 ^ TOP_TWO));
            if (writing) cells[wb[AW-1:0]] <= data_in;
        end

    always @(posedge rclk or negedge reset_n)
        if (!reset_n) begin
            rb <= 0; rg <= 0; empty <= 1; data_out <= 0;
            w_to_r1 <= 0; w_to_r2 <= 0;
        end else begin
            w_to_r1 <= wg;
            w_to_r2 <= w_to_r1;
            rb <= rnext;
            rg <= rg_next;
            empty <= (rg_next == w_to_r2);
            if (reading) data_out <= cells[rb[AW-1:0]];
        end
endmodule
