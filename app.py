"""Run: streamlit run app.py. Offline core UI, plus optional LangGraph engine."""
import os
import uuid
from datetime import date,timedelta
import streamlit as st
from travel_concierge.models import Trip
from travel_concierge.workflow import Planner

st.set_page_config(page_title="Travel Concierge",page_icon="🧭",layout="wide")
st.title("Travel Concierge")
st.caption("Budget-aware trip proposals with durable human review. No bookings or payments.")
engine=st.sidebar.selectbox("Workflow",["Offline SQLite","LangGraph SQLite"])
mode=st.sidebar.selectbox("Providers",["Synthetic demo","Live integrations"])
if mode=="Live integrations" and engine!="LangGraph SQLite":
    st.warning("Live integrations require the LangGraph workflow."); st.stop()
st.info("SYNTHETIC DEMO: sample prices and weather are not real travel offers." if mode=="Synthetic demo" else "Live mode sends trip details to configured providers. Verify quotes before booking.")
provider=None; specialists=None
allow_fallback=False
if mode=="Live integrations":
    from travel_concierge.providers import MCPClient,LiveProvider,FallbackProvider
    from travel_concierge.agents import CrewSpecialists
    try:
        provider=LiveProvider(MCPClient(os.environ["KIWI_MCP_URL"],os.getenv("KIWI_MCP_TOKEN","")),MCPClient(os.environ["TRIVAGO_MCP_URL"],os.getenv("TRIVAGO_MCP_TOKEN","")),os.getenv("KIWI_MCP_TOOL","search_flights"),os.getenv("TRIVAGO_MCP_TOOL","search_hotels"))
        allow_fallback=st.sidebar.checkbox("Allow labeled synthetic fallback if a live tool fails",value=False)
        if allow_fallback:
            provider=FallbackProvider(provider)
        specialists=CrewSpecialists()
    except (KeyError,ValueError,ImportError) as error:
        st.error("Configure optional dependencies and environment variables first: "+str(error)); st.stop()
provider_mode=mode+(" + labeled fallback" if allow_fallback else "")
planner=Planner()
with st.form("trip"):
    left,right=st.columns(2)
    origin=left.text_input("Origin","Cincinnati"); destination=right.text_input("Destination","Chicago")
    departure=left.date_input("Departure",date.today()+timedelta(days=30))
    returning=right.date_input("Return",date.today()+timedelta(days=33))
    travelers=left.number_input("Travelers",1,12,2); budget=right.number_input("Total budget (USD)",min_value=1.0,value=2000.0)
    submit=st.form_submit_button("Create proposal")
if submit:
    try:
        trip=Trip(origin,destination,departure.isoformat(),returning.isoformat(),travelers,budget).validate()
        if engine=="Offline SQLite":
            result=planner.start(trip); st.session_state.run_id=result["id"]
        else:
            from travel_concierge.graph import open_graph
            graph,conn=open_graph(provider=provider,specialists=specialists)
            st.session_state.run_id=str(uuid.uuid4())
            try: graph.invoke({"trip":trip.dict(),"attempt":0,"history":[],"provider_mode":provider_mode},{"configurable":{"thread_id":st.session_state.run_id}})
            finally: conn.close()
        st.session_state.run_engine=engine
    except Exception as error: st.error(str(error))
run_id=st.text_input("Resume trip ID",st.session_state.get("run_id",""))
if run_id:
    try:
        if engine=="Offline SQLite":
            result=planner.get(run_id); proposal=result["history"][-1]
        else:
            from travel_concierge.graph import open_graph
            graph,conn=open_graph(provider=provider,specialists=specialists)
            try: result=dict(graph.get_state({"configurable":{"thread_id":run_id}}).values)
            finally: conn.close()
            if result.get("provider_mode") != provider_mode:
                st.warning("This trip used provider configuration: "+str(result.get("provider_mode"))+". Select the same provider mode before reviewing or re-searching."); st.stop()
            proposal=result["proposal"]
        st.subheader("Proposal"); st.metric("Estimated total",f"${proposal['total']:,.2f}")
        st.json(result)
        if result["status"]=="awaiting_approval":
            decision=st.selectbox("Review decision",["approve","reject"]+(["research"] if result["attempt"]<3 else []))
            if st.button("Submit review"):
                if engine=="Offline SQLite": planner.resume(run_id,decision)
                else:
                    from langgraph.types import Command
                    graph,conn=open_graph(provider=provider,specialists=specialists)
                    try: graph.invoke(Command(resume=decision),{"configurable":{"thread_id":run_id}})
                    finally: conn.close()
                st.rerun()
    except Exception as error: st.error("Unable to load or resume trip: "+str(error))
