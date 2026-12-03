"""Rebuild V1 batch output with rational arithmetic and explicit budgets."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from die import distribution

if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('n B block_tail fdr_tail block_mean fdr_low fdr_high saving_low saving_high'.split())
    for n in range(1, 65):
        for b in (0, (n-1).bit_length(), (n-1).bit_length()+1, 14, 64):
            block = distribution(n, b, 'block')
            fdr = distribution(n, b, 'fdr')
            cost = block['expected_low']
            writer.writerow((n, b, block['timeout'], fdr['timeout'], cost,
                             fdr['expected_low'], fdr['expected_high'],
                             cost - fdr['expected_high'], cost - fdr['expected_low']))
