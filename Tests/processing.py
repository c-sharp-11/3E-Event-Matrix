"""Independent processing expectations; direct tool tests, no MIDI transport."""
from fractions import Fraction

def rows():
    result=[]
    def add(field, tool, lo, hi, fix, x, expected, seed=0, gate=1, kind=0):
        # kind 0 exact, 1 range, 2 strictly below input, 3 strictly above input
        result.append((f'{field} {tool}: input {x}, Lo {lo}, Hi {hi}, Fix {fix}, seed {seed}, gate {gate}', [field,tool,lo,hi,fix,x,seed,gate,kind,expected]))
    for field,m in [('Chan',15),('Num',127),('Val',127)]:
        lo,hi=m//3,2*m//3
        for x in [0,m//2,m]:
            add(field,'THRU',lo,hi,3,x,x)
            add(field,'FIX',lo,hi,3,x,3)
            add(field,'ADD',lo,hi,3,x,min(x+3,hi))
            add(field,'SUB',lo,hi,3,x,max(x-3,lo))
        for tool in ['INC','DEC']:
            for seed in [lo,lo+1,hi-1,hi]:
                v=seed+(2 if tool=='INC' else -2)
                v=lo if v>hi else hi if v<lo else v
                add(field,tool,lo,hi,2,7,v,seed)
            if field!='Val': add(field,tool,lo,hi,2,7,hi,hi,0)
        # Meander stores signed (position+1); seed both directions and boundaries.
        for seed,v in [(lo+1,lo+2),(hi,hi),(-(hi+1),hi-2),(-(lo+2),lo)]:
            add(field,'MEANDER',lo,hi,2,7,v,seed)
        add(field,'RND',lo,hi,0,7,0,kind=1)
        add(field,'RND',lo,lo,0,7,lo)
        if field!='Chan':
            for x in [0,1,63,64,126,127]:
                v=Fraction(x*(hi-lo),127)+lo
                add(field,'SCALE',lo,hi,0,x,int(v+Fraction(1,2)))
            for x in [lo-1,lo,lo+1,hi-1,hi,hi+1]:
                add(field,'INV',lo,hi,0,x,lo+hi-x if lo<=x<=hi else x)
            for x in [0,63,127]: add(field,'CURVE',0,127,64,x,x)
            # Only shape-independent properties; exact curve law not specified.
            for fix in [0,127]:
                for x in [0,127]: add(field,'CURVE',0,127,fix,x,x)
            add(field,'CURVE',0,127,0,63,0,kind=3)
            add(field,'CURVE',0,127,127,63,0,kind=2)
            add(field,'VAL' if field=='Num' else 'NUM',lo,hi,0,63,37)
        if field=='Val':
            for x in [0,7,9,15,16,23,25,119,121,127]:
                add(field,'QUANT',0,127,16,x,min(127,((x+8)//16)*16))
            for gate in [0,1]: add(field,'GATE',lo,hi,0,63,hi if gate else lo,gate=gate)
            for seed in [0,1]: add(field,'LATCH',lo,hi,0,63,lo if seed==0 else hi,seed)
    return result

def routine(field):
    f=field.lower(); target=f
    return f'''@TTool
    slot = 0
    out{field}[0] = tData[1]
    out{field}Lo[0] = tData[2]
    out{field}Hi[0] = tData[3]
    out{field}Fix[0] = tData[4]
    srcChan = 7
    srcNum = 37
    srcVal = 37
    src{field} = tData[5]
    state{field}[0] = tData[6]
    gateState = tData[7]
    {target} = -999
    Call @Process{field}
    if tData[8]=0
        if {target}<>tData[9]
            tFail = 1
        endif
    elseif tData[8]=1
        if {target}<tData[2] OR {target}>tData[3] OR {target}<>(Round {target})
            tFail = 1
        endif
    elseif tData[8]=2
        if {target}>=tData[5] OR {target}<0
            tFail = 1
        endif
    elseif tData[8]=3
        if {target}<=tData[5] OR {target}>127
            tFail = 1
        endif
    endif
    if tFail=1
        Log {{FAIL }}, tData[0], {{ expected }}, tData[9], {{ actual }}, {target}, {{ check mode }}, tData[8]
        Exit
    endif
    Log {{PASS }}, tData[0]
@End
'''

def append_tools(tests,package):
    for field in ['Chan','Num','Val']:
        data=[(name,r) for name,r in rows() if r[0]==field]
        for offset in range(0,len(data),40):
            runner=['@RunPilot','    tFail = 0',f'    Log {{BEGIN {field} tools}}']
            for name,r in data[offset:offset+40]:
                tests.append(name)
                _,tool,*params=r
                values=[len(tests),f'OUT_{field.upper()}_{tool}',*params]
                runner += ['    tData = ['+', '.join(map(str,values))+']','    Call @TTool','    if tFail=1','        Exit','    endif']
            runner += ['    Log {PASS batch complete}','@End']
            package(runner,routine(field))
