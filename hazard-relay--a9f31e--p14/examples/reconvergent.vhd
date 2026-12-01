entity reconvergent is
  generic (inv_ns : natural := 2);
end entity;

architecture timing of reconvergent is
  signal sel, left, right, fast, out_t, out_i : bit := '1';
  signal inv, slow : bit := '0';
begin
  sel <= '0' after 10 ns, '1' after 22 ns;
  fast <= inertial (left and sel) after 1 ns;
  inv  <= inertial (not sel) after inv_ns * 1 ns;
  slow <= inertial (inv and right) after 1 ns;
  out_i <= inertial (fast or slow) after 3 ns;
  out_t <= transport (fast or slow) after 3 ns;
end architecture;
