"""Filter contract and explicit Cookbook wire traces. Channels are zero-based."""
def extend_cases(case, step, on, off, cc):
    def slot(j,typ='CC',mode='MINUS',**fields):
        return [f'inEvt[{j}] = IN_EVT_{typ}',f'selectionMode[{j}] = MODE_'+('FILTER' if mode=='FILTER' else 'SELECT_'+mode)]+[f'{k}[{j}] = {v}' for k,v in fields.items()]
    def filt(j,n=61,typ='CC'):
        return slot(j,typ,'FILTER',inNum='IN_PARAM_FIX',inNumFix=n)
    def sel(j,mode='MINUS',typ='CC',n=60):
        return slot(j,typ,mode,inNum='IN_PARAM_FIX',inNumFix=n,outChan='OUT_CHAN_FIX',outChanFix=3)
    a,b,c=cc(60,100),cc(61,100),cc(62,100)
    case('Filter contract: all off',[],[step(a)]) #614
    case('Filter only: nonmatch and match',filt(0),[step(a,[a]),step(b),step(c,[c])])
    case('Filter only: event type mismatch',filt(7,61,'NOTE'),[step(a,[a])])
    case('Two filters: nonmatch passes once',filt(0)+filt(7,62),[step(a,[a]),step(b),step(c)])
    case('Disabled filter is neutral',slot(0,'OFF','FILTER')+sel(7),[step(a,[cc(60,100,3)]),step(b)])
    case('Disabled selection is neutral',slot(0,'OFF')+filt(7),[step(a,[a]),step(b)])
    case('Filter plus Sel-: no extra thru',sel(0)+filt(7),[step(a,[cc(60,100,3)]),step(b),step(c)]) #620
    case('Filter before Sel-: same semantics',filt(0)+sel(7),[step(a,[cc(60,100,3)]),step(b),step(c)])
    case('Filter plus Sel+: explicit thru only',sel(0,'PLUS')+filt(7),[step(a,[cc(60,100,3)]),step(b),step(c,[c])])
    case('Filter plus Sel-: type mismatch blocks',sel(0,typ='NOTE')+filt(7),[step(a),step(b)])
    case('Filter plus Sel+: type mismatch passes',sel(0,'PLUS','NOTE')+filt(7),[step(a,[a]),step(b)])
    case('Filter priority over two Sel+ paths',sel(0,'PLUS')+sel(1,'PLUS',n=62)+filt(7,60),[step(a),step(b,[b]),step(c,[c,cc(62,100,3)])])
    def notes(name,cfg, pairs):
        steps=[]
        for n,targets in pairs:
            steps += [step(on(n),[on(p,ch) for p,ch in targets],len(targets)),step(off(n),[off(p,ch) for p,ch in targets])]
        case('Cookbook: '+name,cfg,steps)
    case('Cookbook: Channel Routing',slot(0,'ALL','PLUS',inChan='IN_PARAM_FIX',inChanFix=0,outChan='OUT_CHAN_FIX',outChanFix=1),[step(cc(20,80),[cc(20,80,1)]),step(cc(20,80,2),[cc(20,80,2)])])
    notes('Channel Layering',slot(0,'NOTE',inChan='IN_PARAM_FIX',inChanFix=0,outChan='OUT_CHAN_FIX',outChanFix=0)+slot(1,'NOTE',inChan='IN_PARAM_FIX',inChanFix=0,outChan='OUT_CHAN_FIX',outChanFix=1),[(60,[(60,0),(60,1)])])
    case('Cookbook: Keyboard Split',slot(0,'NOTE','PLUS',inNum='IN_PARAM_RANGE_PLUS',inNumLo=64,inNumHi=127,outChan='OUT_CHAN_FIX',outChanFix=1),[step(on(63),[on(63)]),step(off(63),[off(63)]),step(on(64),[on(64,1)],1),step(off(64),[off(64,1)])])
    cfg=[]
    for j,(lo,hi) in enumerate([(0,47),(48,59),(60,127)]): cfg+=slot(j,'NOTE',inNum='IN_PARAM_RANGE_PLUS',inNumLo=lo,inNumHi=hi,outChan='OUT_CHAN_FIX',outChanFix=j)
    notes('Keyboard Multiple Split',cfg,[(n,[(n,j)]) for n,j in [(0,0),(47,0),(48,1),(59,1),(60,2),(127,2)]])
    notes('Transpose',slot(0,'NOTE',outNum='OUT_NUM_ADD',outNumFix=12,outNumHi=127),[(60,[(72,0)]),(72,[(84,0)])])
    def harmony(intervals):
        cfg=[]
        for j,k in enumerate(intervals): cfg+=slot(j,'NOTE',outNum='OUT_NUM_ADD',outNumFix=k,outNumHi=127,outScale=1,scaleRoot=0,scaleMapping='SCALE_QUANTIZE')
        return cfg
    notes('Harmonize in Fifths',harmony([0,7]),[(60,[(60,0),(67,0)]),(65,[(65,0),(72,0)])])
    notes('Seventh Chord Generator',harmony([0,4,7,11]),[(60,[(60,0),(64,0),(67,0),(71,0)]),(62,[(62,0),(65,0),(69,0),(72,0)])])
    case('Cookbook: Velocity Scale',slot(0,'NOTE',outVal='OUT_VAL_SCALE',outValLo=77,outValHi=127),[step(on(60,v=127),[on(60,v=127)],1),step(off(60),[off(60,v=77)])])
    case('Cookbook: Filter CC below 64',slot(0,'CC','FILTER',inNum='IN_PARAM_RANGE_PLUS',inNumLo=0,inNumHi=63),[step(cc(0,100)),step(cc(63,100)),step(cc(64,100),[cc(64,100)]),step(cc(127,100),[cc(127,100)])])
    case('Cookbook: Quantize a Value',slot(0,'CC','PLUS',inNum='IN_PARAM_FIX',inNumFix=20,outVal='OUT_VAL_QUANT',outValFix=16),[step(cc(20,v),[cc(20,w)]) for v,w in [(0,0),(7,0),(9,16),(63,64),(119,112),(127,127)]])
    case('Cookbook: CC Macros',slot(0,'CC',inChan='IN_PARAM_FIX',inChanFix=15,inNum='IN_PARAM_FIX',inNumFix=20,outChan='OUT_CHAN_FIX',outChanFix=1,outNum='OUT_NUM_FIX',outNumFix=36)+slot(1,'CC',inChan='IN_PARAM_FIX',inChanFix=15,inNum='IN_PARAM_FIX',inNumFix=20,outChan='OUT_CHAN_FIX',outChanFix=1,outNum='OUT_NUM_FIX',outNumFix=37),[step(cc(20,v,15),[cc(36,v,1),cc(37,v,1)]) for v in [0,64,127]])
    case('Cookbook: Toggle a CC Value',slot(0,'CC','PLUS',inNum='IN_PARAM_FIX',inNumFix=52,inVal='IN_PARAM_NOT_0',outNum='OUT_NUM_FIX',outNumFix=1,outVal='OUT_VAL_LATCH',outValLo=0,outValHi=127),[step(cc(52,127),[cc(1,0)]),step(cc(52,0)),step(cc(52,127),[cc(1,127)]),step(cc(52,0))])
    case('Cookbook: Radio Buttons (documented Sel+ thru)',slot(0,'CC','PLUS',inNum='IN_PARAM_FIX',inNumFix=52,inVal='IN_PARAM_NOT_0',outNum='OUT_NUM_FIX',outNumFix=20,outVal='OUT_VAL_FIX',outValFix=0)+slot(1,'CC',inNum='IN_PARAM_FIX',inNumFix=53,inVal='IN_PARAM_NOT_0',outNum='OUT_NUM_FIX',outNumFix=20,outVal='OUT_VAL_FIX',outValFix=64),[step(cc(52,127),[cc(20,0)]),step(cc(52,0)),step(cc(53,127),[cc(53,127),cc(20,64)]),step(cc(53,0))])
    notes('Channel Hopping',slot(0,'NOTE',outChan='OUT_CHAN_INC',outChanLo=0,outChanHi=1,outChanFix=1),[(60,[(60,1)]),(61,[(61,0)]),(62,[(62,1)])])
    case('Cookbook: CC to Notes (fader return releases mapped note)',slot(0,'CC','PLUS',inNum='IN_PARAM_FIX',inNumFix=20,outEvt='OUT_EVT_NOTE',outNum='OUT_NUM_VAL'),[step(cc(20,60),[on(60,v=60)],1),step(cc(20,0),[off(60)])])
    case('Cookbook: CC to Pitchbend (as printed: Num Val)',slot(0,'CC','PLUS',inNum='IN_PARAM_FIX',inNumFix=20,outEvt='OUT_EVT_PB',outNum='OUT_NUM_VAL'),[step(cc(20,v),[(224,0,0,v)]) for v in [0,64,127]])
    case('Cookbook: Cycle a value',slot(0,'CC','PLUS',inNum='IN_PARAM_FIX',inNumFix=52,outNum='OUT_NUM_FIX',outNumFix=25,outVal='OUT_VAL_INC',outValLo=0,outValHi=127,outValFix=16),[step(cc(52,127),[cc(25,v)]) for v in [16,32,48,64,80,96,112,0]])
    cfg=[]
    for j in range(4): cfg+=slot(j,'CC','PLUS',inChan='IN_PARAM_FIX',inChanFix=0,inNum='IN_PARAM_FIX',inNumFix=52+j//2,inVal='IN_PARAM_NOT_0',outEvt='OUT_EVT_PC',outChan='OUT_CHAN_FIX',outChanFix=j%2,outNum='OUT_NUM_FIX',outNumFix=1+j//2)
    case('Cookbook: Clip Launching Scenes (documented Sel+ thru)',cfg,[step(cc(52,127),[(192,0,1,127),(192,1,1,127),cc(52,127)]),step(cc(52,0)),step(cc(53,127),[cc(53,127),(192,0,2,127),(192,1,2,127)]),step(cc(53,0))])
    case('Cookbook: Explode the Reverb (both note edges)',slot(0,'NOTE',inNum='IN_PARAM_FIX',inNumFix=64,outEvt='OUT_EVT_CC',outNum='OUT_NUM_FIX',outNumFix=10,outVal='OUT_VAL_FIX',outValFix=127)+slot(1,'NOTE',inNum='IN_PARAM_RANGE_MINUS',inNumLo=64,inNumHi=64,outEvt='OUT_EVT_CC',outNum='OUT_NUM_FIX',outNumFix=10,outVal='OUT_VAL_FIX',outValFix=0),[step(on(64),[cc(10,127)]),step(off(64),[cc(10,127)]),step(on(65),[cc(10,0)]),step(off(65),[cc(10,0)])])
    notes('Polytonal Excursion (Quant mapping)',harmony([0,7])+['outScale[1] = 9'],[(60,[(60,0),(67,0)]),(62,[(62,0),(69,0)])])
    # Drop recipes: unmatched releases are currently forwarded, even for dropped attacks.
    case('Cookbook: Drop Every Second Note (Step+ 1)',slot(0,'NOTE',outNum='OUT_NUM_VAL',outDrop='OUT_DROP_PLUS',outDropStep=2),[step(on(60),[]),step(off(60),[off(0)]),step(on(61),[on(100)],1),step(off(61),[off(100)])])
    cfg=slot(0,'NOTE',outDrop='OUT_DROP_MINUS',outDropStep=6)+slot(1,'NOTE',outDrop='OUT_DROP_MINUS',outDropStep=5)
    steps=[]
    for k in range(7):
        n=60+k; count=int(k%6==0)+int(k%5==0)
        steps += [step(on(n),[on(n)]*count,count),step(off(n),[off(n)]*2)]
    case('Cookbook: Evolving Rhythms (Step- 5 and 4)',cfg,steps)
