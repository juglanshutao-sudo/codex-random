library ieee;
use ieee.std_logic_1164.all;

entity turnaround is
end entity;

architecture sim of turnaround is
    signal link : std_logic_vector(3 downto 0);
    signal left_en, right_en : boolean := false;
begin
    link <= "0011" when left_en else "ZZZZ";
    link <= "0100" when right_en else "ZZZZ";
    process
    begin
        wait for 2 ns;
        left_en <= true;
        wait for 3 ns;
        right_en <= true;
        wait for 3 ns;
        left_en <= false;
        wait for 2 ns;
        right_en <= false;
        wait;
    end process;
end architecture;
