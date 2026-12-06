"""Pace repeated model attempts without changing prompts or reusing responses."""
import asyncio
import math
import time
from datetime import datetime,timezone
from inspect_ai.solver import solver,generate as generate_solver

class TrialPacer:
    def __init__(self,gap_seconds,*,clock=time.monotonic,sleep=asyncio.sleep,previous_finished=None):
        self.gap=float(gap_seconds)
        if not math.isfinite(self.gap) or self.gap<0:
            raise ValueError('Trial gap must be finite and nonnegative')
        self.clock=clock;self.sleep=sleep;self.last_finished={};self.locks={};self.previous_finished=previous_finished or {}

    async def run(self,key,operation,metadata=None):
        # Separate event loops are separate evaluation invocations.
        scope=(asyncio.get_running_loop(),key)
        lock=self.locks.setdefault(scope,asyncio.Lock())
        async with lock:
            previous=self.last_finished.get(scope,self.previous_finished.get(key))
            wait_started=self.clock()
            if previous is not None:
                while (remaining:=previous+self.gap-self.clock())>0:
                    await self.sleep(remaining)
            started=self.clock()
            info={'trial_gap_seconds':self.gap,'trial_wait_seconds':started-wait_started,
                  'since_previous_model_completion_seconds':None if previous is None else started-previous}
            if metadata is not None:metadata.update(info)
            try:
                result=await operation()
            finally:
                self.last_finished[scope]=self.clock()
            return result,info

@solver
def paced_generate(gap_seconds,previous_completed_at=None):
    previous_completed_at=previous_completed_at or {}
    wall=datetime.now(timezone.utc);mono=time.monotonic()
    previous={key:mono-(wall-datetime.fromisoformat(value)).total_seconds() for key,value in previous_completed_at.items()}
    pacer=TrialPacer(gap_seconds,previous_finished=previous)
    base=generate_solver(cache=False)
    async def solve(state,generate):
        if str(state.model) in previous_completed_at:state.metadata['previous_model_attempt_completed_at']=previous_completed_at[str(state.model)]
        async def operation():
            state.metadata['model_attempt_started_at']=datetime.now(timezone.utc).isoformat()
            try:
                return await base(state,generate)
            finally:
                state.metadata['model_attempt_completed_at']=datetime.now(timezone.utc).isoformat()
        result,_=await pacer.run(str(state.model),operation,state.metadata)
        return result
    return solve
