"""LangGraph orchestrates four specialists; interrupt node has no external side effects."""
import sqlite3
from typing import TypedDict
from .models import Trip
from .providers import DemoProvider
from .agents import DemoSpecialists
from .workflow import MAX_ATTEMPTS

class State(TypedDict, total=False):
    trip: dict
    provider_mode: str
    attempt: int
    proposal: dict
    notes: dict
    history: list
    status: str
    decision: str

def build_graph(checkpointer, provider=None, specialists=None):
    from langgraph.graph import StateGraph, START, END
    from langgraph.types import interrupt
    provider=provider or DemoProvider()
    specialists=specialists or DemoSpecialists()

    def flight(state):
        trip=Trip(**state["trip"]).validate()
        attempt=state.get("attempt",0)+1
        if attempt>MAX_ATTEMPTS: raise ValueError("Search limit exceeded")
        quote=provider.flights(trip,attempt)
        return {"attempt":attempt,"status":"searching","proposal":{"flight":quote},"notes":{"flight":specialists.run("flight",quote)}}
    def hotel(state):
        quote=provider.hotels(Trip(**state["trip"]),state["attempt"])
        return {"proposal":{**state["proposal"],"hotel":quote},"notes":{**state["notes"],"hotel":specialists.run("hotel",quote)}}
    def climate(state):
        data=provider.climate(Trip(**state["trip"]))
        return {"proposal":{**state["proposal"],"climate":data},"notes":{**state["notes"],"climate":specialists.run("climate",data)}}
    def review(state):
        trip=Trip(**state["trip"])
        allowance=40*trip.travelers*trip.nights
        total=round(state["proposal"]["flight"]["price"]+state["proposal"]["hotel"]["price"]+allowance,2)
        proposal={**state["proposal"],"total":total,"currency":"USD","daily_allowance":allowance,"within_budget":total<=trip.budget,"attempt":state["attempt"]}
        return {"proposal":proposal,"history":state.get("history",[])+[proposal],"notes":{**state["notes"],"review":specialists.run("review",proposal)},"status":"awaiting_approval"}
    def approval(state):
        # On resume this node restarts, but no quotes or agent calls are repeated.
        decision=interrupt({"proposal":state["proposal"],"notes":state["notes"],"attempt":state["attempt"],"allowed":["approve","reject"]+(["research"] if state["attempt"]<MAX_ATTEMPTS else [])})
        if decision not in ("approve","reject","research"): raise ValueError("Invalid review decision")
        if decision=="research" and state["attempt"]>=MAX_ATTEMPTS: raise ValueError("Search limit reached")
        return {"decision":decision,"status":{"approve":"approved","reject":"rejected","research":"searching"}[decision]}
    def after_review(state):
        return "flight" if not state["proposal"]["within_budget"] and state["attempt"]<MAX_ATTEMPTS else "approval"
    builder=StateGraph(State)
    for name,node in [("flight",flight),("hotel",hotel),("climate",climate),("review",review),("approval",approval)]: builder.add_node(name,node)
    builder.add_edge(START,"flight"); builder.add_edge("flight","hotel"); builder.add_edge("hotel","climate"); builder.add_edge("climate","review")
    builder.add_conditional_edges("review",after_review,{"flight":"flight","approval":"approval"})
    builder.add_conditional_edges("approval",lambda s:"flight" if s["decision"]=="research" else "end",{"flight":"flight","end":END})
    return builder.compile(checkpointer=checkpointer)

def open_graph(path="checkpoints.sqlite",provider=None,specialists=None):
    from langgraph.checkpoint.sqlite import SqliteSaver
    connection=sqlite3.connect(path,check_same_thread=False)
    return build_graph(SqliteSaver(connection),provider,specialists),connection
