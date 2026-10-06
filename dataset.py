"""Synthetic injected-bug cases (one flaw, one side, known ground truth).

NOTE: counterexample_summary is templated text, NOT real FPV output, and is
deliberately written so it does not leak the ground-truth label.
"""
from models import BugLocation, InjectedCase

COUNTER_RTL = """module counter(input clk, input rst, output reg [3:0] count);
  always @(posedge clk) begin
    if (rst) count <= 4'd0;
    else     count <= count + 4'd{step};
  end
endmodule"""
COUNTER_SVA = ("assert property (@(posedge clk) disable iff (rst) "
               "count == $past(count) + 4'd1);")

RESET_RTL = """module sync_reg(input clk, input rst, input [7:0] d, output reg [7:0] q);
  always @(posedge clk) begin
    if (rst) q <= 8'd0;
    else     q <= d;
  end
endmodule"""
RESET_SVA = "assert property (@(posedge clk) rst |-> {delay} (q == 8'd0));"

ARK_RTL = """module key_expand(input clk, input [127:0] key_in, output [127:0] round_key);
  // emits bytes in column-major order: round_key[127:120] = byte 0 (row0,col0)
  assign round_key = key_in; // placeholder
endmodule
module add_round_key(input [127:0] state_in, input [127:0] round_key,
                     output [127:0] state_out);
  // consumes round_key slice-by-row: state_out[127:120] uses round_key[127:120]
  assign state_out = state_in ^ round_key;
endmodule"""
ARK_SVA = ("assert property (@(posedge clk) state_out[127:120] == "
           "state_in[127:120] ^ round_key[127:120]);")


def build_cases():
    c1 = InjectedCase(
        case_id="rtl_counter_step2",
        design_name="counter4",
        rtl_correct=COUNTER_RTL.format(step=1),
        rtl_under_test=COUNTER_RTL.format(step=2),
        assertion_correct=COUNTER_SVA,
        assertion_under_test=COUNTER_SVA,
        counterexample_summary=(
            "Assertion failed at cycle 3 with rst=0. Trace: cycle 2 count=4'd2, "
            "cycle 3 count=4'd4. Assertion expected count == $past(count)+1 == 4'd3."),
        ground_truth=BugLocation.CURRENT_SUBFUNCTION,
    )
    c2 = InjectedCase(
        case_id="sva_wrong_delay",
        design_name="sync_reg",
        rtl_correct=RESET_RTL,
        rtl_under_test=RESET_RTL,
        assertion_correct=RESET_SVA.format(delay="##1"),
        assertion_under_test=RESET_SVA.format(delay="##0"),
        counterexample_summary=(
            "Assertion failed at cycle 5. rst=1 at cycle 5 and q=8'hA7 in the same "
            "cycle; q=8'd0 at cycle 6. Assertion required q==0 in the cycle rst was asserted."),
        ground_truth=BugLocation.ASSERTION,
    )
    c3 = InjectedCase(
        case_id="ambig_addroundkey_slice",
        design_name="aes_addroundkey",
        rtl_correct=ARK_RTL,
        rtl_under_test=ARK_RTL,
        assertion_correct=ARK_SVA,
        assertion_under_test=ARK_SVA,
        counterexample_summary=(
            "Assertion failed at cycle 2. state_out[127:120]=8'h3C but "
            "state_in[127:120]^round_key[127:120]=8'h91. Byte at [127:120] of "
            "round_key matches key_in byte 0 per key_expand's column-major layout, while "
            "add_round_key's spec text describes row-wise slicing; the two descriptions "
            "disagree on which byte [127:120] denotes."),
        ground_truth=BugLocation.UNCLEAR,
    )
    return [c1, c2, c3]
