module replay_tb #(parameter AW=2);
    reg reset_n=1, wclk=0, rclk=0, put=0, take=0;
    reg [15:0] data_in=0;
    wire [15:0] data_out;
    wire full, empty;
    async_fifo #(.AW(AW)) dut(reset_n,wclk,rclk,put,take,data_in,data_out,full,empty);
    integer fp, status, w, r, issue_w, issue_r, word, idx=0;
    reg accepted_w, accepted_r;
    string filename;
    initial begin
        if (!$value$plusargs("events=%s",filename)) $fatal(1,"missing events");
        fp = $fopen(filename,"r");
        if (fp == 0) $fatal(1,"cannot open events");
        #1 reset_n=0; #1 reset_n=1;
        status=$fscanf(fp,"%d %d %d %d %d",w,r,issue_w,issue_r,word);
        while (status == 5) begin
            put=issue_w; take=issue_r; data_in=word;
            #1;
            accepted_w=w && put && !full;
            accepted_r=r && take && !empty;
            wclk=w; rclk=r;
            #1;
            $display("ROW %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",
                idx,accepted_w,accepted_r,data_out,dut.wb,dut.rb,dut.wg,dut.rg,
                dut.r_to_w1,dut.r_to_w2,dut.w_to_r1,dut.w_to_r2,full,empty,reset_n);
            wclk=0; rclk=0; idx=idx+1;
            status=$fscanf(fp,"%d %d %d %d %d",w,r,issue_w,issue_r,word);
        end
        if (!$feof(fp)) $fatal(1,"invalid vector row");
        $fclose(fp);
        $finish;
    end
endmodule
