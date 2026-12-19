"""Independent public suite, 10 disclosed inputs per candidate; not the official evaluator."""
from pathlib import Path
import hashlib
import struct
from non_lang import ir
from .verify_arm64 import PROGRAMS, ROOT, seeded_reference, MASK

cases = [
 ('zeros', [0]*8),
 ('ones', [1]*8),
 ('twos', [2]*8),
 ('maximums', [MASK]*8),
 ('high_bit', [1<<63]*8),
 ('ascending', list(range(8))),
 ('alternating', [0,1,2,3,4,5,6,7]),
 ('overflow', [MASK,1,MASK,1,MASK,1,MASK,1]),
 ('mixed_extremes', [0,MASK,1<<63,(1<<63)-1,2,3,MASK-1,1]),
 ('single_odd', [0,2,4,6,8,10,12,13]),
]

def main():
 for index,(name,sha,steps) in enumerate(PROGRAMS):
  code=(ROOT/name).read_bytes()
  assert hashlib.sha256(code).hexdigest()==sha
  for case_name,values in cases:
   ref=seeded_reference(code,struct.pack('<8Q',*values))
   expected=sum(v%2==0 for v in values) if index==0 else sum(values)&MASK
   assert ref.exit_code==0 and ref.steps==steps
   assert ref.memory[:64]==struct.pack('<8Q',*values) and ref.memory[72:]==bytes(184)
   assert struct.unpack_from('<Q',ref.memory,64)[0]==expected
   print(f'PASS {name} {case_name}: {values} steps={ref.steps}',flush=True)
  print(f'PUBLIC-INDEPENDENT {name}: 10/10',flush=True)

if __name__=='__main__':main()
