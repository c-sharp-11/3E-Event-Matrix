"""V6: drop sequences, scale mapping and numeric PB conversion."""
DROP='''@TDrop
    slot = tData[1]
    outDrop[slot] = tData[2]
    outDropStep[slot] = tData[3]
    outDropRnd[slot] = tData[4]
    gateState = tData[5]
    dropEvent = NO
    Call @ProcessDrop
    if dropEvent<>tData[6] OR stateDrop[slot]<>tData[7]
        Log {FAIL }, tData[0], { drop expected }, tData[6], { actual }, dropEvent, { state expected }, tData[7], { actual }, stateDrop[slot]
        tFail = 1
        Exit
    endif
    Log {PASS }, tData[0]
@End
'''
SCALE='''@TScale
    slot = 0
    evt = tData[1]
    outScale[0] = tData[2]
    scaleMapping[0] = tData[3]
    scaleRoot[0] = tData[4]
    scaleAnchor[0] = tData[5]
    num = tData[6]
    Call @ProcessScale
    if num<>tData[7]
        Log {FAIL }, tData[0], { expected }, tData[7], { actual }, num
        tFail = 1
        Exit
    endif
    Log {PASS }, tData[0]
@End
'''
PB='''@TNumericPB
    srcEvt = tData[1]
    srcNum = tData[2]
    srcValRaw = tData[3]
    Call @PB2Value
    if srcVal<>tData[4]
        Log {FAIL }, tData[0], { decoded expected }, tData[4], { actual }, srcVal
        tFail = 1
        Exit
    endif
    evt = tData[5]
    num = srcNum
    val = srcVal
    Call @Value2PB
    if num<>tData[6] OR val<>tData[7]
        Log {FAIL }, tData[0], { expected }, tData[6], { / }, tData[7], { actual }, num, { / }, val
        tFail = 1
        Exit
    endif
    Log {PASS }, tData[0]
@End
'''
def append_additional(tests,package):
    def batch(label,routine,call,rows,init=()):
        runner=['@RunPilot','    tFail = 0',f'    Log {{BEGIN {label}}}',*init]
        for name,params in rows:
            tests.append(name)
            runner += ['    tData = ['+', '.join(map(str,[len(tests),*params]))+']',f'    Call @{call}','    if tFail=1','        Exit','    endif']
        package(runner+['    Log {PASS batch complete}','@End'],routine)
    rows=[]
    # Interleave slots and closed gates; oracle counts only open events.
    counts=[0,0]
    for i in range(12):
        for slot,mode,period in [(0,'PLUS',3),(1,'MINUS',4)]:
            gate=int(i%4!=2); n=counts[slot]
            drop=int(gate and ((n%period==0) if mode=='PLUS' else (n%period!=0)))
            counts[slot]+=gate
            rows.append((f'Drop {mode} slot {slot} event {i} gate {gate}',[slot,'OUT_DROP_'+mode,period,0,gate,drop,counts[slot]%period]))
    for mode,p in [('NEVER',100),('RND',0),('RND',100)]:
        for gate in [0,1]:
            rows.append((f'Drop {mode} probability {p} gate {gate}',[0,'OUT_DROP_'+mode,3,p,gate,int(mode=='RND' and p==100 and gate),counts[0]%3]))
    batch('drop sequences',DROP,'TDrop',rows,['    FillArray stateDrop, 0, NUM_SLOTS'])
    rows=[]
    scales={1:[0,2,4,5,7,9,11],2:[0,2,4,7,9],10:[0,2,3,5,7,8,11],19:[0,2,4,6,8,10],23:[0,7],24:[0,4,7],25:[0,4,7,11]}
    for idx,notes in scales.items():
        for root in ([0,4,11] if idx==1 else [4]):
            for x in [0,1,11,36,37,42,47,48,126,127]:
                candidates=[root+12*k+d for k in range(-2,13) for d in notes]
                y=max(0,min(127,min(candidates,key=lambda p:(abs(p-x),p))))
                rows.append((f'Quant scale {idx} root {root} pitch {x}',[144,idx,'SCALE_QUANTIZE',root,3,x,y]))
    # Step: test interior range; out-of-range policy not yet specified.
    for idx,notes in scales.items():
        for root,anchor in [(0,3),(4,4)]:
            for x in [anchor*12-3,anchor*12-1,anchor*12,anchor*12+1,anchor*12+len(notes)-1,anchor*12+len(notes)]:
                q,r=divmod(x-anchor*12,len(notes)); y=anchor*12+root+12*q+notes[r]
                rows.append((f'Step scale {idx} root {root} anchor {anchor} pitch {x}',[144,idx,'SCALE_STEP',root,anchor,x,y]))
    rows += [('Scale bypass non-note',[176,1,'SCALE_QUANTIZE',0,3,61,61]),('Scale disabled',[144,0,'SCALE_QUANTIZE',0,3,61,61])]
    # Representative coverage, avoid excessive transfers: 60 rows per build.
    for i in range(0,len(rows),60): batch('scale mapping',SCALE,'TScale',rows[i:i+60])
    rows=[]
    for v in [0,1,127,128,129,8128,8191,8192,8193,8256,16256,16382,16383]:
        hi,lo=divmod(v,128)
        rows.append((f'PB roundtrip {v}',[224,lo,hi,v,224,lo,hi]))
    for v in [0,1,63,64,65,126,127]:
        rows.append((f'CC to PB {v}',[176,20,v,v,224,0,v]))
    for v in [0,64,127]: rows.append((f'CC unchanged {v}',[176,20,v,v,176,20,v]))
    batch('numeric PB',PB,'TNumericPB',rows)
