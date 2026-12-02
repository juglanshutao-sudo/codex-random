;!knitout-2
;;Carriers: A B
tuck + f3 A ;!source: rib.py:20
tuck - f3 B ;!source: rib.py:21
tuck + b1 A ;!source: rib.py:22
rack 2
xfer f3 b1 ;!source: transfer helper / 1
knit - b1 A B ;!source: rib.py:25
tuck + f8 A ; an unrelated sample
drop f8
rack -1
xfer b1 f0 ;!source: transfer helper / 2
tuck + f0 B ; a co-parent of the downstream loop
knit - f0 A ;!source: rib.py:31
drop f0 ;!source: bind.py:9
