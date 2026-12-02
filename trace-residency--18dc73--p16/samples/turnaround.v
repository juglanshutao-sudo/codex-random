`timescale 1ns/1ns
module tap(input wire data);
endmodule

module top;
  reg left_en, right_en;
  reg [3:0] left_word, right_word;
  tri [3:0] link;
  assign link = left_en ? left_word : 4'bzzzz;
  assign link = right_en ? right_word : 4'bzzzz;
  wire data = link[0];
  tap monitor(data);

  initial begin
    $dumpfile("turnaround.vcd");
    $dumpvars(0, top);
    left_en = 0; right_en = 0;
    left_word = 4'b0011; right_word = 4'b0100;
    #2 left_en = 1;
    #3 right_en = 1;   // contention resolves to 0xxx
    #3 left_en = 0;
    #2 $dumpoff;
    #1 right_en = 0;   // hidden while recording is suspended
    #2 $dumpon;
    #2 left_en = 1;
    #3 $finish;
  end
endmodule
