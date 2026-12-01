from datetime import date,timedelta
import pytest
pytest.importorskip('langgraph')
pytest.importorskip('langgraph.checkpoint.sqlite')
from langgraph.types import Command
from travel_concierge.graph import open_graph
from travel_concierge.models import Trip

def test_sqlite_interrupt_resume(tmp_path):
    path=str(tmp_path/'graph.sqlite'); config={'configurable':{'thread_id':'durable'}}
    t=Trip('Cincinnati','Chicago',(date.today()+timedelta(days=30)).isoformat(),(date.today()+timedelta(days=33)).isoformat(),2,2000)
    graph,conn=open_graph(path)
    result=graph.invoke({'trip':t.dict(),'attempt':0,'history':[]},config)
    assert '__interrupt__' in result
    displayed=result['proposal']; conn.close()
    graph,conn=open_graph(path)
    result=graph.invoke(Command(resume='approve'),config)
    assert result['status']=='approved' and result['proposal']==displayed
    conn.close()

def test_graph_budget_limit(tmp_path):
    graph,conn=open_graph(str(tmp_path/'graph.sqlite'))
    t=Trip('A','B',(date.today()+timedelta(days=30)).isoformat(),(date.today()+timedelta(days=33)).isoformat(),2,1)
    result=graph.invoke({'trip':t.dict(),'attempt':0,'history':[]},{'configurable':{'thread_id':'budget'}})
    assert result['attempt']==3 and len(result['history'])==3
    conn.close()
