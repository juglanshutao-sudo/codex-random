"""Independent pencil search. Stores carried scores, not archive game states."""
from game import WELLS, Survey, State, play, recommend

COUNTEREXAMPLE = "flip B, core A, core B, flip C, core E, flip C, flip B, lay A, flip B, flip B".split(", ")

def oracle(survey, state):
    # Count all legal futures from raw column strings and compute marginal scores.
    rates = [survey.tariffs(p) for p in range(2)]

    def continuations(wells, index, tokens, turn, free):
        if free == 0:
            return {}
        options = {}
        sign = 1 if turn == 0 else -1
        def commit(label, changed, i, t, f, gain=0):
            scores = continuations(changed,i,t,1-turn,f)
            their_pick = min if turn == 0 else max
            options[label] = sign*gain + (their_pick(scores.values()) if scores else 0)
        if index < 8:
            pair = survey.cards[index]
            for col in range(4):
                for label, letters in (("lay",pair),("flip",pair[::-1])):
                    changed = list(wells)
                    for offset,letter in enumerate(letters):
                        changed[col+offset] += letter
                    commit(label+" "+WELLS[col], changed, index+1, tokens, free)
        if index == 8 or tokens[turn]:
            for col, core in enumerate(wells):
                if core:
                    value = 1 + sum(rates[turn].get(core[i:i+2],0) for i in range(len(core)-1))
                    changed = list(wells)
                    changed[col] = ""
                    token_copy = list(tokens)
                    if index < 8:
                        token_copy[turn] -= 1
                    commit("core "+WELLS[col], changed, index, token_copy, free-(index==8), value)
        if not options:
            commit("pass",wells,index,tokens,free-1)
        return options
    bank = 0
    for p,entries in enumerate(state.archive):
        for _,core in entries:
            bank += (1 if p==0 else -1)*(1+sum(rates[p].get(core[i:i+2],0) for i in range(len(core)-1)))
    return {m:value+bank for m,value in continuations(state.wells,state.used,state.permits,state.player,2-state.closing).items()}

def main():
    survey=Survey.deal(29)
    state=State.start(survey)
    for m in COUNTEREXAMPLE:
        state=play(survey,state,m)
    values=oracle(survey,state)
    assert values["lay A"]==4 and values["lay D"]==values["flip A"]==6
    print("Seed 29 after turn 10. Final Amber margin under best replies:")
    print("   ".join(f"{m}: {v:+}" for m,v in values.items()))
    move=recommend(survey,state)
    assert values[move]==6
    print("Selected:",move, "guaranteed margin", values[move])
    for seed in (9,17,29,61):
        survey=Survey.deal(seed)
        state=State.start(survey)
        # Retain all four regular drills into the seventh strip; stopping bounds
        # must count optional drills, and unused permits expire on the eighth lay.
        for i in range(7):
            state=play(survey,state,"lay "+WELLS[i%4])
        while state.closing<2:
            values=oracle(survey,state)
            best=(max,min)[state.player](values.values())
            chosen=recommend(survey,state)
            assert values[chosen]==best
            state=play(survey,state,chosen)
    print("PASS • exact choices match independent endgame enumeration with unused drills and both closing turns")

if __name__=="__main__":
    main()
