"""Strict normalized provider contracts; live results never become agent instructions."""
import json
import re
import urllib.request
from urllib.parse import urlparse, urlencode

BAD = re.compile(r"ignore (?:all |previous )?instructions|system prompt|<\/?(?:system|script)|you are now|api[_ -]?key|execute code", re.I)

def safe_text(value):
    text = str(value)[:1000]
    return "[filtered untrusted instruction]" if BAD.search(text) else text

class DemoProvider:
    source = "SYNTHETIC DEMO — not live inventory"
    def flights(self, trip, attempt):
        return {"price": round((280 - attempt*35)*trip.travelers,2), "currency":"USD", "label":"Demo return flight", "source":self.source}
    def hotels(self, trip, attempt):
        rooms = (trip.travelers + 1)//2
        return {"price": round((135-attempt*20)*rooms*trip.nights,2), "currency":"USD", "label":"Demo hotel, two guests per room", "source":self.source}
    def climate(self, trip):
        return {"summary":"Synthetic mild weather; consult a forecast before departure", "source":self.source}

class MCPClient:
    """JSON-RPC POST adapter for a preconfigured stateless MCP gateway.

    This is not a universal streamable-HTTP/SSE session client. Gateways must expose
    tools/call with a JSON result; endpoint-specific tool schemas must be configured.
    """
    def __init__(self, url, token="", timeout=20):
        if urlparse(url).scheme != "https":
            raise ValueError("Live MCP endpoints must use HTTPS")
        self.url, self.token, self.timeout = url, token, timeout
    def call(self, name, arguments):
        payload = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":name,"arguments":arguments}}).encode()
        headers = {"Content-Type":"application/json","Accept":"application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        with urllib.request.urlopen(urllib.request.Request(self.url,data=payload,headers=headers),timeout=self.timeout) as response:
            body = json.loads(response.read(1_000_000))
        if "error" in body or body.get("result",{}).get("isError"):
            raise RuntimeError("MCP gateway returned a tool error")
        result = body["result"]
        if "structuredContent" in result:
            return result["structuredContent"]
        text = next(c["text"] for c in result["content"] if c.get("type") == "text")
        return json.loads(text)

def normalize_quote(raw):
    import math
    price = raw["price"]
    if isinstance(price,bool) or not isinstance(price,(float,int)) or not math.isfinite(price) or price < 0:
        raise ValueError("Provider quote needs a finite nonnegative numeric price")
    if raw.get("currency") != "USD":
        raise ValueError("Provider must quote total trip cost in USD")
    return {"price":float(price),"currency":"USD","label":safe_text(raw.get("label","Provider option")),"source":"Live provider (availability unverified until booking)"}

class LiveProvider:
    def __init__(self, flight_client, hotel_client, flight_tool="search_flights",hotel_tool="search_hotels"):
        self.flight_client,self.hotel_client=flight_client,hotel_client
        self.flight_tool,self.hotel_tool=flight_tool,hotel_tool
    def flights(self,trip,attempt):
        return normalize_quote(self.flight_client.call(self.flight_tool,{**trip.dict(),"attempt":attempt,"quote_basis":"all travelers, round trip, USD"}))
    def hotels(self,trip,attempt):
        return normalize_quote(self.hotel_client.call(self.hotel_tool,{**trip.dict(),"attempt":attempt,"quote_basis":"all rooms, full stay, USD"}))
    def climate(self,trip):
        # Geocoding is required because destination is a city, not coordinates.
        url="https://geocoding-api.open-meteo.com/v1/search?"+urlencode({"name":trip.destination,"count":1,"language":"en"})
        with urllib.request.urlopen(url,timeout=15) as response:
            places=json.load(response).get("results",[])
        if not places:
            raise ValueError("Destination could not be geocoded")
        place=places[0]
        url="https://api.open-meteo.com/v1/forecast?"+urlencode({"latitude":place["latitude"],"longitude":place["longitude"],"daily":"temperature_2m_max,temperature_2m_min,precipitation_sum","timezone":"auto","forecast_days":16})
        with urllib.request.urlopen(url,timeout=15) as response:
            daily=json.load(response)["daily"]
        days=[{k:v[i] for k,v in daily.items()} for i,d in enumerate(daily["time"]) if trip.departure <= d < trip.returning]
        return {"source":"Open-Meteo forecast (not historical climate)","location":safe_text(place["name"]),"days":days,"summary":"Forecast only covers available dates; empty days means trip is outside forecast horizon"}

class FallbackProvider:
    """Explicit opt-in; never silently substitute demo inventory for live results."""
    def __init__(self, primary):
        self.primary,self.demo=primary,DemoProvider()
    def _call(self,name,trip,attempt=None):
        args=(trip,) if attempt is None else (trip,attempt)
        try:
            return getattr(self.primary,name)(*args)
        except (OSError,ValueError,RuntimeError,KeyError,StopIteration):
            result=getattr(self.demo,name)(*args)
            result['source']='SYNTHETIC FALLBACK — live '+name+' unavailable; not bookable'
            return result
    def flights(self,trip,attempt): return self._call('flights',trip,attempt)
    def hotels(self,trip,attempt): return self._call('hotels',trip,attempt)
    def climate(self,trip): return self._call('climate',trip)
