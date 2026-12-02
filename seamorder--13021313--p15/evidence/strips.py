"""Emit the 64-patch narrow-strip print and assembly stress case."""
import json

def rectangle(lo,hi):
    return [[lo,0],[hi,0],[hi,64],[lo,64]]

print(json.dumps({'boundary':rectangle(0,64),
                  'pieces':{f'Strip_{i+1:02}':rectangle(i,i+1) for i in range(64)}}))
