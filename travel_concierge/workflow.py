"""Offline engine: bounded search with durable human-review state."""
import json
import sqlite3
import uuid
from .models import Trip
from .providers import DemoProvider

MAX_ATTEMPTS=3

def search(trip, provider, attempt):
    flight=provider.flights(trip,attempt)
    hotel=provider.hotels(trip,attempt)
    climate=provider.climate(trip)
    allowance=40*trip.travelers*trip.nights
    total=round(flight["price"]+hotel["price"]+allowance,2)
    return {"flight":flight,"hotel":hotel,"climate":climate,"daily_allowance":allowance,"total":total,"within_budget":total<=trip.budget,"currency":"USD","attempt":attempt,
            "review":"Estimate includes flights, hotel and USD 40/person/night allowance. Taxes, visas, transfers and availability require manual verification."}

class Planner:
    def __init__(self,path="travel.sqlite",provider=None):
        self.path,self.provider=path,provider or DemoProvider()
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS trips (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    def _save(self,state):
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR REPLACE INTO trips VALUES (?,?)",(state["id"],json.dumps(state)))
        return state
    def get(self,run_id):
        with sqlite3.connect(self.path) as db:
            row=db.execute("SELECT payload FROM trips WHERE id=?",(run_id,)).fetchone()
        if not row: raise KeyError("Unknown trip ID")
        return json.loads(row[0])
    def start(self,trip):
        trip.validate()
        state={"id":str(uuid.uuid4()),"trip":trip.dict(),"attempt":0,"status":"searching","history":[]}
        return self._advance(state)
    def _advance(self,state):
        trip=Trip(**state["trip"])
        while state["attempt"] < MAX_ATTEMPTS:
            state["attempt"]+=1
            quote=search(trip,self.provider,state["attempt"])
            state["history"].append(quote)
            if quote["within_budget"]: break
        state["status"]="awaiting_approval"
        return self._save(state)
    def resume(self,run_id,decision):
        state=self.get(run_id)
        if state["status"]!="awaiting_approval": raise ValueError("Trip is not awaiting approval")
        if decision=="approve": state["status"]="approved"
        elif decision=="reject": state["status"]="rejected"
        elif decision=="research":
            if state["attempt"]>=MAX_ATTEMPTS: raise ValueError("Three-attempt search limit reached; create a revised trip")
            return self._advance(state)
        else: raise ValueError("Use approve, reject or research")
        return self._save(state)
