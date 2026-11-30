"""Sequence tests through SelectEvent, with explicit expected MIDI traces."""
RESET='''@TIntegrationReset
    Call @TReset
    FillArray inEvt, IN_EVT_OFF, NUM_SLOTS
    FillArray inChan, IN_PARAM_ANY, NUM_SLOTS
    FillArray inNum, IN_PARAM_ANY, NUM_SLOTS
    FillArray inVal, IN_PARAM_ANY, NUM_SLOTS
    FillArray selectionMode, MODE_SELECT_MINUS, NUM_SLOTS
    FillArray outEvt, OUT_EVT_THRU, NUM_SLOTS
    FillArray outChan, OUT_CHAN_THRU, NUM_SLOTS
    FillArray outNum, OUT_NUM_THRU, NUM_SLOTS
    FillArray outVal, OUT_VAL_THRU, NUM_SLOTS
    FillArray outDrop, OUT_DROP_NEVER, NUM_SLOTS
    FillArray outScale, 0, NUM_SLOTS
    FillArray scaleMapping, SCALE_STEP, NUM_SLOTS
    FillArray scaleRoot, 0, NUM_SLOTS
    FillArray scaleAnchor, 3, NUM_SLOTS
    FillArray outDropStep, 2, NUM_SLOTS
    FillArray stateChan, 0, NUM_SLOTS
    FillArray stateNum, 0, NUM_SLOTS
    FillArray stateVal, 0, NUM_SLOTS
    FillArray stateDrop, 0, NUM_SLOTS
@End
@TIntegration
    numMidiSpy = 0
    if tData[2]=0
        Call @HandleHoldTrigger
    else
        srcEvt = tData[2]
        srcChan = tData[3]
        srcNum = tData[4]
        srcVal = tData[5]
        srcValRaw = srcVal
        allowThru = YES
        Call @SelectEvent
    endif
    if numMidiSpy<>tData[6]
        Log {FAIL }, tData[0], { step }, tData[1], { count expected }, tData[6], { actual }, numMidiSpy
        tFail = 1
        Exit
    endif
    if numMidiSpy>0
        for i=0 to (numMidiSpy*4)-1
            if midiSpy[i]<>tData[10+i]
                Log {FAIL }, tData[0], { step }, tData[1], { byte index }, i, { expected }, tData[10+i], { actual }, midiSpy[i]
                tFail = 1
                Exit
            endif
        endfor
    endif
    Call @CountActiveNotes
    if numPlayingNotes<>tData[7] OR numHeldNotes<>tData[8] OR holdState<>tData[9] OR numActiveNotes<>(tData[7]+tData[8])
        Log {FAIL }, tData[0], { step }, tData[1], { playing/held/hold actual }, numPlayingNotes, { / }, numHeldNotes, { / }, holdState
        tFail = 1
        Exit
    endif
@End
'''
def append_integration(tests,package):
    cases=[]
    def on(n,c=0,v=100): return (144,c,n,v)
    def off(n,c=0,v=0): return (128,c,n,v)
    def cc(n,v,c=0): return (176,c,n,v)
    def step(e,outs=(),p=0,h=0,s=0): return (e,outs,p,h,s)
    def case(name,config,steps):
        # Independent wire-level ledger for scenarios without unmatched releases.
        active=set()
        for _,outs,_,_,_ in steps:
            for evt,ch,n,v in outs:
                if evt==144 and v>0: active.add((ch,n))
                elif evt==128 or evt==144: active.discard((ch,n))
        assert not active, (name,active)
        cases.append((name,config,steps))
    note=['inEvt[0] = IN_EVT_NOTE']
    hold=(0,0,0,0)
    for field,lo,hi in [('Chan',2,5),('Num',60,63)]:
        for mode,seq in [('INC',[lo+1,lo+2,lo+3,lo]),('DEC',[hi-1,hi-2,lo,hi]),('MEANDER',[lo+1,lo+2,hi,hi-1])]:
            seed=hi if mode=='DEC' else lo+1 if mode=='MEANDER' else lo
            cfg=note+[f'out{field}[0] = OUT_{field.upper()}_{mode}',f'out{field}Lo[0] = {lo}',f'out{field}Hi[0] = {hi}',f'out{field}Fix[0] = 1',f'state{field}[0] = {seed}']
            def mapped(n,k,offflag=False): return (off if offflag else on)(n if field=='Chan' else seq[k],seq[k] if field=='Chan' else 0)
            steps=[step(on(70),[mapped(70,0)],1),step(on(71),[mapped(71,1)],2),step(off(70),[mapped(70,0,True)],1),step(on(72),[mapped(72,2)],2),step(off(71),[mapped(71,1,True)],1),step(on(73),[mapped(73,3)],2),step(off(73),[mapped(73,3,True)],1),step(off(72),[mapped(72,2,True)])]
            case(f'Polyphonic {field} {mode}, interleaved release',cfg,steps)
    cfg=note+['outChan[0] = OUT_CHAN_INC','outChanLo[0] = 0','outChanHi[0] = 3','outChanFix[0] = 1','outDrop[0] = OUT_DROP_MINUS','outDropStep[0] = 2']
    case('Dropped retrigger preserves original channel',cfg,[step(on(60),[on(60,1)],1),step(on(60),[],1),step(off(60),[off(60,1)])])
    case('Drop and Capture preserve held note',cfg,[step(on(60),[on(60,1)],1),step(hold,[],0,1,2),step(off(60),[],0,1,2),step(on(60),[],0,1,2),step(on(60),[off(60,1)]),])
    case('Drop and Latch toggle only accepted events',cfg,[step(hold,[],0,0,1),step(on(60),[on(60,1)],0,1,1),step(off(60),[],0,1,1),step(on(60),[],0,1,1),step(on(60),[off(60,1)],0,0,1),step(hold)])
    case('Layer first and last slot, reverse release order',note+['inEvt[7] = IN_EVT_NOTE','outChan[7] = OUT_CHAN_FIX','outChanFix[7] = 5','outNum[7] = OUT_NUM_ADD','outNumFix[7] = 12','outNumHi[7] = 127'],[step(on(60),[on(60),on(72,5)],2),step(on(64),[on(64),on(76,5)],4),step(off(64),[off(64),off(76,5)],2),step(off(60),[off(60),off(72,5)])])
    case('Same input pitch on two channels',note,[step(on(60,1),[on(60,1)],1),step(on(60,2),[on(60,2)],2),step(off(60,1),[off(60,1)],1),step(off(60,2),[off(60,2)])])
    case('Global filter prevents note state allocation',note+['inEvt[7] = IN_EVT_NOTE','selectionMode[7] = MODE_FILTER','inNum[7] = IN_PARAM_FIX','inNumFix[7] = 61'],[step(on(60),[on(60)],1),step(on(61),[],1),step(off(61),[],1),step(off(60),[off(60)])])
    case('Scale Step and channel hopping',note+['outScale[0] = 1','scaleMapping[0] = SCALE_STEP','scaleRoot[0] = 4','scaleAnchor[0] = 3','outChan[0] = OUT_CHAN_INC','outChanLo[0] = 0','outChanHi[0] = 3','outChanFix[0] = 1'],[step(on(36),[on(40,1)],1),step(on(37),[on(42,2)],2),step(off(36),[off(40,1)],1),step(off(37),[off(42,2)])])
    case('Quantize distinct pitches with mapped release',note+['outScale[0] = 1','scaleMapping[0] = SCALE_QUANTIZE','scaleRoot[0] = 0'],[step(on(61),[on(60)],1),step(on(63),[on(62)],2),step(off(61),[off(60)],1),step(off(63),[off(62)])])
    case('CC to Note with independent source keys', ['inEvt[0] = IN_EVT_CC','outEvt[0] = OUT_EVT_NOTE','outChan[0] = OUT_CHAN_INC','outChanLo[0] = 0','outChanHi[0] = 3','outChanFix[0] = 1'],[step(cc(60,100),[on(60,1)],1),step(cc(61,100),[on(61,2)],2),step(cc(60,0),[off(60,1)],1),step(cc(61,0),[off(61,2)])])
    case('PB to Note using fixed note and velocity', ['inEvt[0] = IN_EVT_PB','outEvt[0] = OUT_EVT_NOTE','outNum[0] = OUT_NUM_FIX','outNumFix[0] = 60','outVal[0] = OUT_VAL_GATE','outValLo[0] = 0','outValHi[0] = 100'],[step((224,0,0,65),[on(60)],1),step((224,0,0,64),[off(60)])])
    case('CC to PB wire bytes', ['inEvt[0] = IN_EVT_CC','outEvt[0] = OUT_EVT_PB'],[step(cc(20,v),[(224,0,0,v)]) for v in [0,1,63,64,65,127]])
    case('CC macro two destinations and unrelated thru', ['inEvt[0] = IN_EVT_CC','inEvt[7] = IN_EVT_CC','selectionMode[0] = MODE_SELECT_PLUS','inNum[0] = IN_PARAM_FIX','inNumFix[0] = 20','inNum[7] = IN_PARAM_FIX','inNumFix[7] = 20','outNum[0] = OUT_NUM_FIX','outNumFix[0] = 36','outNum[7] = OUT_NUM_FIX','outNumFix[7] = 37'],[step(cc(20,100),[cc(36,100),cc(37,100)]),step(cc(21,64),[cc(21,64)]),step(cc(20,0),[cc(36,0),cc(37,0)])])
    from cookbook import extend_cases
    extend_cases(case, step, on, off, cc)
    for offset in range(0,len(cases),6):
        runner=['@RunPilot','    tFail = 0','    midiSpy = []','    Log {BEGIN integration sequences}']
        for name,cfg,steps in cases[offset:offset+6]:
            tests.append(name); n=len(tests)
            runner += ['    Call @TIntegrationReset', *['    '+x for x in cfg]]
            for j,(e,outs,p,h,s) in enumerate(steps,1):
                row=[n,j,*e,len(outs),p,h,s,*[x for event in outs for x in event]]
                runner += ['    tData = ['+', '.join(map(str,row))+']','    Call @TIntegration','    if tFail=1','        Exit','    endif']
            runner += [f'    Log {{PASS {n}: {name}}}']
        package(runner+['    Log {PASS batch complete}','@End'],RESET)
