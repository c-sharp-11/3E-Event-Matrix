"""Build Event Matrix note-state pilot. Python 3, standard library only."""
import argparse
import re
from pathlib import Path

COMPACT = """@TCompact
    Call @TReset
    FillArray inEvt, IN_EVT_OFF, NUM_SLOTS
    FillArray inChan, IN_PARAM_ANY, NUM_SLOTS
    FillArray inNum, IN_PARAM_ANY, NUM_SLOTS
    FillArray inVal, IN_PARAM_ANY, NUM_SLOTS
    FillArray selectionMode, MODE_SELECT_MINUS, NUM_SLOTS
    inEvt[0] = tData[1]
    if tData[2]=1
        selectionMode[0] = MODE_SELECT_PLUS
    endif
    if tData[3]=1
        inChan[0] = tData[4]
        inChanLo[0] = tData[5]
        inChanHi[0] = tData[6]
        inChanFix[0] = tData[5]
    elseif tData[3]=2
        inNum[0] = tData[4]
        inNumLo[0] = tData[5]
        inNumHi[0] = tData[6]
        inNumFix[0] = tData[5]
    elseif tData[3]=3
        inVal[0] = tData[4]
        inValLo[0] = tData[5]
        inValHi[0] = tData[6]
        inValFix[0] = tData[5]
    endif
    outChan[0] = OUT_CHAN_FIX
    outChanFix[0] = 8
    srcEvt = tData[7]
    srcChan = tData[8]
    srcNum = tData[9]
    srcVal = tData[10]
    srcValRaw = srcVal
    allowThru = YES
    Call @SelectEvent
    if numMidiSpy<>tData[11]
        Log {FAIL }, tData[0], { count expected }, tData[11], { actual }, numMidiSpy
        tFail = 1
        Exit
    endif
    if tData[11]=1
        if midiSpy[0]<>tData[7] OR midiSpy[1]<>8 OR midiSpy[2]<>tData[9] OR midiSpy[3]<>tData[10]
            Log {FAIL }, tData[0], { output }, midiSpy[0], { }, midiSpy[1], { }, midiSpy[2], { }, midiSpy[3]
            tFail = 1
            Exit
        endif
    endif
    Log {PASS }, tData[0]
@End
"""
CONVERSION = """@TConversion
    slot = 0
    srcEvt = tData[1]
    srcNum = tData[2]
    srcValRaw = tData[3]
    outEvt[0] = tData[4]
    Call @PB2Value
    Call @SetGateState
    Call @ProcessEvt
    if gateState<>tData[5] OR evt<>tData[6]
        Log {FAIL }, tData[0], { gate expected }, tData[5], { actual }, gateState, { evt expected }, tData[6], { actual }, evt
        tFail = 1
        Exit
    endif
    Log {PASS }, tData[0]
@End
"""
def build(source):
    tests = []
    lines = []
    def emit(*code):
        lines.extend(code)
    def check(expr, expected):
        emit(f"    if {expr}<>{expected}", f"        Log {{FAIL {len(tests)+1}: {expr} expected {expected}, actual }}, {expr}", "        tFail = 1", "        Exit", "    endif")
    def setnote(index, state, ch=0, num=60):
        emit(f"    noteState[_INDEX] = {index}", "    Call @GetNoteState", f"    noteState[_STATE] = {state}", f"    noteState[_CHAN] = {ch}", f"    noteState[_NUM] = {num}", "    Call @SetNoteState")
    def finish(name):
        n=len(tests)+1
        tests.append(name)
        emit(f"    Log {{PASS {n}: {name}}}", "@End")
        routines.append(f"@T{n}\n"+"\n".join(lines)+"\n")
        lines.clear()
    routines=[]
    # Independent raw storage checks, including all bank boundaries.
    for bank in range(16):
        idx=bank*1024+(1023 if bank%2 else 0)
        setnote(idx,1,15,127)
        check(f"state_{bank}[{idx%1024}]",2047)
        check("numActiveNotes",1)
        check("activeNotes[0]",idx)
        emit("    Call @GetNoteState")
        check("noteState[_STATE]",1)
        check("noteState[_CHAN]",15)
        check("noteState[_NUM]",127)
        setnote(idx,2,0,0)
        check(f"state_{bank}[{idx%1024}]",2048)
        check("numActiveNotes",1)
        setnote(idx,0)
        check(f"state_{bank}[{idx%1024}]",-1)
        check("numActiveNotes",0)
        finish(f"Memory bank {bank}")
    # Split into separate builds below to keep editor size bounded.
    setnote(60,1); setnote(61,1); setnote(62,2)
    check("numActiveNotes",3)
    setnote(61,0)
    check("numActiveNotes",2); check("activeNotes[0]",60); check("activeNotes[1]",62)
    emit("    Call @CountActiveNotes")
    check("numPlayingNotes",1); check("numHeldNotes",1)
    setnote(60,0); setnote(62,0)
    check("numActiveNotes",0)
    finish("Swap and pop middle entry")
    setnote(60,1); setnote(61,2); setnote(62,1)
    emit("    holdState = HOLD_STATE_CAPTURE", "    Call @CaptureNotes", "    Call @CountActiveNotes")
    check("numPlayingNotes",0); check("numHeldNotes",3)
    emit("    Call @ReleaseHeldNotes")
    check("numActiveNotes",0); check("state_0[60]",-1); check("state_0[61]",-1); check("state_0[62]",-1)
    finish("Capture and release three notes")
    setnote(60,2); setnote(61,1); setnote(62,2)
    emit("    Call @ReleaseHeldNotes", "    Call @CountActiveNotes")
    check("numActiveNotes",1); check("activeNotes[0]",61); check("numPlayingNotes",1); check("numHeldNotes",0)
    check("state_0[60]",-1); check("state_0[62]",-1)
    setnote(61,0)
    finish("Release held notes preserves playing note")
    # Each scenario starts with independent state and default slot processing.
    def start():
        emit("    Call @TReset")
    def event(n, on=True, velocity=100):
        emit("    slot = 0", "    srcChan = 0", f"    srcNum = {n}", f"    srcEvt = {'MIDI_NOTE_ON' if on else 'MIDI_NOTE_OFF'}", f"    srcValRaw = {velocity if on else 0}", "    Call @ProcessEvent")
    def output(*events):
        check("numMidiSpy",len(events))
        for j,e in enumerate(events):
            for k,v in enumerate(e): check(f"midiSpy[{j*4+k}]",v)
    def hold(): emit("    Call @HandleHoldTrigger")
    def counts(playing,held):
        emit("    Call @CountActiveNotes")
        check("numPlayingNotes",playing); check("numHeldNotes",held); check("numActiveNotes",playing+held)
    on=lambda n,ch=0:(144,ch,n,100)
    off=lambda n,ch=0:(128,ch,n,0)
    start(); event(60); counts(1,0); event(60,False); counts(0,0); output(on(60),off(60)); finish("Normal play")
    start(); event(60); event(60); counts(1,0); output(on(60),off(60),on(60)); finish("Retrigger")
    start(); event(60); hold(); event(60,False); counts(0,1); check("holdState",2); output(on(60)); finish("Capture suppresses physical release")
    start(); event(60); hold(); event(61); counts(1,1); event(61,False); counts(0,1); output(on(60),on(61),off(61)); finish("New note during capture")
    start(); event(60); event(61); hold(); event(60,False); event(61,False); event(60); counts(0,1); check("holdState",2); output(on(60),on(61),off(60)); finish("Capture partial release")
    start(); event(60); hold(); event(60,False); event(60); counts(0,0); check("holdState",0); output(on(60),off(60)); finish("Capture auto exit")
    start(); event(60); hold(); event(61); hold(); counts(0,2); check("holdState",2); output(on(60),on(61)); finish("Late capture")
    start(); hold(); event(60); event(60,False); counts(0,1); check("holdState",1); output(on(60)); finish("Latch holds new note")
    start(); hold(); event(60); event(60,False); event(60); counts(0,0); check("holdState",1); output(on(60),off(60)); finish("Latch toggle")
    start(); hold(); event(60); event(61); hold(); counts(0,0); check("holdState",0); output(on(60),on(61),off(61),off(60)); finish("Latch exit releases all")
    start(); event(60); hold(); event(60,False); hold(); counts(0,0); check("holdState",0); output(on(60),off(60)); finish("Capture manual exit")
    start(); event(60); emit("    evt = MIDI_NOTE_ON", "    gateState = GATE_OPEN", "    dropEvent = YES", "    chan = 3", "    num = 72", "    Call @HandleNoteState"); check("state_0[60]",60); counts(1,0); output(on(60)); finish("Dropped retrigger preserves mapping")
    start(); emit("    outChan[0] = OUT_CHAN_FIX", "    outChanFix[0] = 3", "    outNum[0] = OUT_NUM_FIX", "    outNumFix[0] = 72"); event(60); emit("    outChanFix[0] = 4", "    outNumFix[0] = 73"); event(61); event(60,False); event(61,False); counts(0,0); output(on(72,3),on(73,4),off(72,3),off(73,4)); finish("Polyphonic mapped release (forced differing candidates)")
    # Selection tests: expected routing is computed from the configured predicate,
    # independently of the Mozaic selection implementation.
    def routing():
        start()
        for field, value in [('inEvt','IN_EVT_OFF'),('inChan','IN_PARAM_ANY'),('inNum','IN_PARAM_ANY'),('inVal','IN_PARAM_ANY'),('selectionMode','MODE_SELECT_MINUS'),('outEvt','OUT_EVT_THRU'),('outChan','OUT_CHAN_FIX'),('outNum','OUT_NUM_THRU'),('outVal','OUT_VAL_THRU'),('outDrop','OUT_DROP_NEVER'),('outScale','0')]:
            emit(f"    FillArray {field}, {value}, NUM_SLOTS")
        for j in range(8): emit(f"    outChanFix[{j}] = {j+8}")
    def route(e):
        t,c,n,v=e
        emit("    numMidiSpy = 0",f"    srcEvt = {t}",f"    srcChan = {c}",f"    srcNum = {n}",f"    srcVal = {v}",f"    srcValRaw = {v}","    allowThru = YES","    Call @SelectEvent")
    def mapped(e,j=0): return (e[0],j+8,e[2],e[3])
    def config(j,typ='CC',mode='MINUS'):
        emit(f"    inEvt[{j}] = IN_EVT_{typ}",f"    selectionMode[{j}] = MODE_SELECT_{mode}" if mode!='FILTER' else f"    selectionMode[{j}] = MODE_FILTER")
    compact = []
    def row(name, typ, mode, field, pred, lo, hi, e, expected):
        compact.append([len(tests)+1,typ,mode,field,pred,lo,hi,*e,expected])
        tests.append(name)
        routines.append("")
    e=(176,2,60,100)
    row("All slots off blocks input",0,0,0,0,0,0,e,0)
    types=[('NOTE',144,2),('NOTE',128,2),('CC',176,3),('PC',192,4),('PB',224,5),('PP',160,6),('CP',208,7)]
    for typ,t,k in types:
        a=(t,2,60,0 if t==128 else 64)
        row(f"Event type {typ} ({t}) matches",k,0,0,0,0,0,a,1)
        row(f"Any accepts {typ} ({t})",1,0,0,0,0,0,a,1)
        row(f"Event type mismatch {typ} ({t})",3 if typ!='CC' else 2,0,0,0,0,0,a,0)
    for field,idx,maximum in [('Chan',1,15),('Num',2,127),('Val',3,127)]:
        lo,hi=maximum//3,2*maximum//3
        for pred,mode in enumerate(['ANY','FIX','RANGE_PLUS','RANGE_MINUS']):
            for v in sorted({0,lo-1,lo,lo+1,hi-1,hi,hi+1,maximum}):
                a=list(e); a[idx]=v
                match={'ANY':True,'FIX':v==lo,'RANGE_PLUS':lo<=v<=hi,'RANGE_MINUS':not lo<=v<=hi}[mode]
                row(f"{field} {mode} value {v}",3,0,idx,pred,lo,hi,a,int(match))
    for v in [0,1,127]:
        row(f"Val >0 with Sel+ value {v}",3,1,3,4,0,0,(176,2,60,v),int(v>0))
    routing(); config(0,'NOTE','PLUS'); config(1,'NOTE','PLUS'); route(e); output(e); finish("Two unmatched Sel+ slots forward once")
    routing(); config(0,'NOTE','PLUS'); config(1); route(e); output(e,mapped(e,1)); finish("Thru before selected output")
    routing(); config(0); config(1,'NOTE','PLUS'); route(e); output(mapped(e),e); finish("Thru after selected output")
    routing(); config(0); config(7); route(e); output(mapped(e),mapped(e,7)); finish("First and last slot both process")
    routing(); config(7); route(e); output(mapped(e,7)); route((144,2,60,100)); output(); finish("Last slot match followed by mismatch")
    routing(); config(0); config(7,mode='FILTER'); route(e); output(); finish("Last slot filter blocks first slot")
    routing(); config(0,mode='FILTER'); config(7); route(e); output(); finish("First slot filter blocks last slot")
    routing(); config(0,'NOTE','FILTER'); route(e); output(e); finish("Nonmatching filter passes input")
    routing(); config(0); config(1); emit("    inNum[1] = IN_PARAM_FIX", "    inNumFix[1] = 61", "    inVal[1] = IN_PARAM_NOT_0"); a=(176,2,60,0); route(a); output(mapped(a)); finish("Unrelated zero value does not filter")
    routing(); config(0); config(1); emit("    inVal[1] = IN_PARAM_NOT_0"); a=(176,2,60,0); route(a); output(); finish("Matching zero value globally suppressed")
    # Remove logging routines' bodies rather than leaving empty conditional branches.
    for name in ['LogInput','LogOutput','LogFiltered','LogConfig']:
        source=re.sub(r"(?ms)^@"+name+r"\b.*?^@End\b", "@"+name+"\n@End",source)
    source=re.sub(r"(?m)^\s*Log \{3E Event Matrix\}\s*$", "",source)
    source=re.sub(r"(?ms)(^@SendMidiThruOnce\b.*?SendMIDiThru)[^@]*?^@End",r"\1\n    endif\n@End",source)
    spy = """@SendMidi
    if numMidiSpy>=256
        Log {FAIL MIDI spy overflow}
        tFail = 1
        Exit
    endif
    midiSpy[numMidiSpy*4] = out[0]
    midiSpy[numMidiSpy*4+1] = out[1]
    midiSpy[numMidiSpy*4+2] = out[2]
    midiSpy[numMidiSpy*4+3] = out[3]
    Inc numMidiSpy
@End"""
    source,n=re.subn(r"(?ms)^@SendMidi\b.*?^@End\b",spy,source)
    if n!=1: raise ValueError("SendMidi wrapper missing")
    source=re.sub(r"(?mi)^\s*SendMidiThru\s*$", "        Call @SpyMidiThru",source)
    source += "\n@SpyMidiThru\n    out = [srcEvt, srcChan, srcNum, srcValRaw]\n    Call @SendMidi\n@End\n"
    reset=["@TReset", "    numMidiSpy = 0", "    holdState = HOLD_STATE_OFF", "    numActiveNotes = 0"]
    reset += [f"    FillArray state_{i}, -1" for i in range(16)]
    reset += ["    outEvt[0] = OUT_EVT_THRU", "    outChan[0] = OUT_CHAN_THRU", "    outNum[0] = OUT_NUM_THRU", "    outVal[0] = OUT_VAL_THRU", "    outDrop[0] = OUT_DROP_NEVER", "    outScale[0] = 0", "@End"]
    source += "\n"+"\n".join(reset)+"\n"
    # Conversion tests isolate event selection and gate logic from field tools.
    conversion=[]
    for t in [144,128,176,192,224,160,208]:
        for target in range(7):
            raw=64 if t!=128 else 0
            gate=int(t!=128 and t!=224)
            expected=t if target==0 else ((144 if gate else 128) if target==1 else [0,0,176,192,224,160,208][target])
            tests.append(f"Conversion {t} to output type {target}")
            conversion.append([len(tests),t,0,raw,target,gate,expected])
    for v in [0,1,8127,8128,8191,8192,8193,8256,8257,16383]:
        tests.append(f"PB gate at {v}")
        gate=int(abs(v-8192)>64)
        conversion.append([len(tests),224,v%128,v//128,1,gate,144 if gate else 128])
    for t in [176,192,160,208]:
        tests.append(f"Zero gate for {t}")
        conversion.append([len(tests),t,0,0,1,0,128])
    batches=[]
    def package(runner, extra):
        code,count=re.subn(r"(?ms)(^@OnLoad\b.*?)(^@End\b)",r"\1    Call @RunPilot\n\2",source,count=1)
        if count!=1: raise ValueError("OnLoad not found")
        code += "\n"+"\n".join(runner)+"\n"+extra
        if len(code.splitlines())>3000: raise ValueError("Line budget exceeded")
        batches.append(code)
    def explicit(first,last):
        runner=["@RunPilot","    tFail = 0", "    numMidiSpy = 0", "    midiSpy = []", "    Log {BEGIN Event Matrix tests}"]
        for n in range(first,last+1):
            runner += [f"    Call @T{n}", "    if tFail=1", "        Exit", "    endif"]
        runner += ["    Log {PASS batch complete}", "@End"]
        package(runner,"\n".join(routines[first-1:last]))
    for first,last in [(1,5),(6,10),(11,15),(16,19),(20,22),(23,25),(26,28),(29,31),(32,32)]: explicit(first,last)
    for offset in range(0,len(compact),60):
        rows=compact[offset:offset+60]
        runner=["@RunPilot","    tFail = 0","    midiSpy = []","    Log {BEGIN compact selection}"]
        for r in rows:
            runner += ["    tData = ["+", ".join(map(str,r))+"]", "    Call @TCompact", "    if tFail=1", "        Exit", "    endif"]
        runner += ["    Log {PASS batch complete}","@End"]
        extra=COMPACT
        package(runner,extra)
    explicit(154,158); explicit(159,163)
    runner=["@RunPilot","    tFail = 0","    Log {BEGIN conversion}"]
    for r in conversion:
        runner += ["    tData = ["+", ".join(map(str,r))+"]","    Call @TConversion","    if tFail=1","        Exit","    endif"]
    runner += ["    Log {PASS batch complete}","@End"]
    package(runner,CONVERSION)
    from processing import append_tools
    append_tools(tests, package)
    from additional import append_additional
    append_additional(tests, package)
    from integration import append_integration
    append_integration(tests, package)
    return batches, tests

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("--out",type=Path,default=Path("Test Builds"))
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    batches, tests = build(args.source.read_text(encoding="utf-8-sig"))
    for old in args.out.glob("em-pilot-*.moz"):
        old.unlink()
    (args.out/"test-cases.md").write_text("# Event Matrix regression tests\n\n"+"\n".join(f"{i}. {name}" for i,name in enumerate(tests,1))+"\n")
    for i,code in enumerate(batches,1):
        path=args.out/f"em-pilot-{i}.moz"
        path.write_text(code,encoding="utf-8")
        print(f"{path}: {len(code.splitlines())} lines")
