"""Read archived BLS 2023 report HTML and write the predetermined Table 2 extract to stdout."""
import argparse
import csv
import sys
from html.parser import HTMLParser
from pathlib import Path

CATEGORIES = {'Food at home':'food_home', 'Food away from home':'food_away',
              'Housing':'housing', 'Transportation':'transportation'}
HEADER = ['Item','All consumer units','Lowest 20 percent','Second 20 percent',
          'Third 20 percent','Fourth 20 percent','Highest 20 percent']


class ReportTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.row = []
        self.cell = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.active = dict(attrs).get('data-title') == 'table-2'
        if self.active:
            if tag == 'tr':
                self.row = []
            elif tag in ('td','th'):
                self.cell = []

    def handle_data(self, data):
        if self.active and self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == 'table':
            self.active = False
        if self.active:
            if tag in ('td','th') and self.cell is not None:
                self.row.append(' '.join(''.join(self.cell).split()))
                self.cell = None
            elif tag == 'tr':
                self.rows.append(self.row)


def extract(html):
    parser=ReportTable()
    parser.feed(html)
    if not parser.rows or parser.rows[0]!=HEADER:
        raise ValueError("expected the five 2023 income quintiles in Table 2")
    amounts={}
    for row in parser.rows:
        if row and row[0] in CATEGORIES:
            if row[0] in amounts or len(row)!=len(HEADER):
                raise ValueError(f"ambiguous category: {row[0]}")
            amounts[row[0]]=[int(v.replace(',','')) for v in row[2:]]
    if set(amounts)!=set(CATEGORIES):
        raise ValueError("expected all four expenditure categories")
    yield ['sample',*CATEGORIES.values()]
    for i in range(5):
        yield [f'Q{i+1}',*(amounts[name][i] for name in CATEGORIES)]


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('html',type=Path)
    args=cli.parse_args()
    csv.writer(sys.stdout,lineterminator='\n').writerows(extract(args.html.read_text(encoding='utf-8')))
