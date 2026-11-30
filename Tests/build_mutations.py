import argparse
import re
from pathlib import Path
from build_tests import build
MUTATIONS=[
('filter-only-block','if hasFilter=YES','if NO',29,615),
('filter-extra-thru','elseif inEvt[slot]>IN_EVT_OFF AND selectionMode[slot]=MODE_SELECT_PLUS','elseif inEvt[slot]>IN_EVT_OFF AND selectionMode[slot]<>MODE_SELECT_MINUS',30,620),
('pb-round','val = RoundDown (val / 128)','val = val / 128',10,46),
('range-lo','srcChan>=inChanLo[slot]','srcChan>inChanLo[slot]',10,73),
('range-hi','srcChan<=inChanHi[slot]','srcChan<inChanHi[slot]',10,76),
('range-minus','chanMatch = NOT ((srcChan>=inChanLo[slot]) AND (srcChan<=inChanHi[slot]))','chanMatch = ((srcChan>=inChanLo[slot]) AND (srcChan<=inChanHi[slot]))',10,79),
('thru-once','allowThru = NO','allowThru = YES',13,154),
('last-slot','FillArray process, NO, NUM_SLOTS','FillArray process, NO, NUM_SLOTS-1',13,158),
('global-filter','if filtered=-1\n\n        if hasSelection=NO','if YES\n\n        if hasSelection=NO',14,159),
('zero-filter','if srcVal=0 AND filtered=-1','if srcVal<0 AND filtered=-1',11,151),
]
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('source',type=Path); parser.add_argument('--out',type=Path,default=Path('Mutation Builds')); a=parser.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    src=a.source.read_text(encoding='utf-8-sig')
    for oldfile in a.out.glob('em-mutation-*.moz'): oldfile.unlink()
    early = [
        ('swap-pop',17,4,r'(?m)(activeNotes\[idxRemove\]\s*=\s*activeNotes\[)numActiveNotes-1\]',r'\g<1>numActiveNotes]'),
        ('capture',23,6,r'(?ms)(elseif holdState=HOLD_STATE_CAPTURE\s*//[^\n]*\n.*?else\s*\n\s*noteState\[_STATE\]\s*=\s*)NOTE_STATE_ON(?=\s*\n\s*endif)',r'\g<1>NOTE_STATE_HOLD'),
        ('mapped-release',32,9,r'(?m)^\s*chan\s*=\s*noteState\[_CHAN\]\s*\n\s*num\s*=\s*noteState\[_NUM\][ \t]*$', '\n                // MUTATION: keep computed output channel and number'),
    ]
    for name,test,batch,pattern,replacement in early:
        mutant,n=re.subn(pattern,replacement,src)
        if n!=1: raise ValueError((name,n))
        code=build(mutant)[0][batch-1]
        code=re.sub(r'(?ms)^@RunPilot\n.*?^@End$',f'@RunPilot\n    tFail = 0\n    numMidiSpy = 0\n    midiSpy = []\n    Call @T{test}\n    if tFail=1\n        Exit\n    endif\n    Log {{PASS batch complete}}\n@End',code)
        (a.out/f'em-mutation-{name}.moz').write_text(code)
        print(f'Generated mutation: {name} (expected failure: test {test})')
    for name,old,new,batch,test in MUTATIONS:
        if old not in src: raise ValueError(name)
        code=build(src.replace(old,new,1))[0][batch-1]
        (a.out/f'em-mutation-{name}.moz').write_text(code)
        print(f'Generated mutation: {name} (expected failure: test {test})')
