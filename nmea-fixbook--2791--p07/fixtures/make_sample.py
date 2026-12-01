"""Produce the openly reproducible synthetic audit case in this directory."""
from pathlib import Path

def frame(body):
    checksum = 0
    for ch in body.encode("ascii"):
        checksum ^= ch
    return f"${body}*{checksum:02X}"

def rmc(t, d, status="A", lon="00230.000", mode="A"):
    return frame(f"GPRMC,{t},{status},4800.000,N,{lon},E,0,0,{d},,,{mode}")

def gga(t, q="1", lon="00230.000"):
    return frame(f"GPGGA,{t},4800.000,N,{lon},E,{q},07,1.2,42.5,M,47.0,M,,")

if __name__ == "__main__":
    corrupt = rmc("000005", "010125")
    lines = [gga("000000.100"), rmc("235959.900", "311224"),
             rmc("000001", "010125"), gga("000001", q="4"),
             gga("000002", q="0"), rmc("000002", "010125", status="V"),
             rmc("000003", "010125"), gga("000003", lon="00231.000"),
             rmc("000004", "010125"), gga("000004"), gga("000004"),
             corrupt[:-2] + ("00" if corrupt[-2:] != "00" else "FF"),
             gga("000005"), rmc("000006", "010125"),
             gga("000007", q="6"), rmc("000007", "010125", mode="E"),
             frame("GPVTG,0,T,,M,0,N,0,K,A")]
    Path(__file__).with_name("midnight.nmea").write_text("\n".join(lines)+"\n", encoding="ascii")
