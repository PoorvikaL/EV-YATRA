import requests

ROUTES = "https://routes.googleapis.com/directions/v2:computeRoutes"
PLACES = "https://places.googleapis.com/v1/places:searchNearby"

def decode_polyline(s):
    out, i, lat, lng = [], 0, 0, 0
    while i < len(s):
        vals = []
        for _ in range(2):
            result = shift = 0
            while True:
                b = ord(s[i]) - 63
                i += 1
                result |= (b & 31) << shift
                shift += 5
                if b < 32:
                    break
            vals.append(~(result >> 1) if result & 1 else result >> 1)
        lat += vals[0]; lng += vals[1]
        out.append({"lat": lat / 1e5, "lng": lng / 1e5})
    return out

def get_route(origin, destination, key):
    headers = {"Content-Type":"application/json", "X-Goog-Api-Key":key,
               "X-Goog-FieldMask":"routes.distanceMeters,routes.polyline.encodedPolyline"}
    body = {"origin":{"address":origin}, "destination":{"address":destination},
            "travelMode":"DRIVE"}
    r = requests.post(ROUTES, headers=headers, json=body, timeout=30)
    r.raise_for_status()
    route = r.json()["routes"][0]
    return {"distance_km":route["distanceMeters"]/1000,
            "path":decode_polyline(route["polyline"]["encodedPolyline"])}

def find_chargers_near_route(path, key, max_searches=6):
    if not path: return []
    step = max(1, len(path)//max_searches)
    headers = {"Content-Type":"application/json", "X-Goog-Api-Key":key,
               "X-Goog-FieldMask":"places.id,places.displayName,places.formattedAddress,places.location,places.googleMapsUri"}
    found = {}
    for point in path[::step][:max_searches]:
        body = {"includedTypes":["electric_vehicle_charging_station"], "maxResultCount":10,
                "locationRestriction":{"circle":{"center":{"latitude":point["lat"],"longitude":point["lng"]},"radius":10000}}}
        r = requests.post(PLACES, headers=headers, json=body, timeout=30)
        r.raise_for_status()
        for p in r.json().get("places", []):
            loc = p.get("location", {})
            found[p.get("id")] = {"name":p.get("displayName",{}).get("text","EV charger"),
                "address":p.get("formattedAddress",""), "lat":loc.get("latitude"),
                "lng":loc.get("longitude"), "uri":p.get("googleMapsUri","")}
    return list(found.values())

def map_html(key, route, stations):
    import json
    # Use the same API key for the browser map; demo key is intended for prototyping.
    return f"""<!doctype html><html><body style='margin:0'><div id='map' style='height:520px;width:100%'></div>
    <script>
    const route={json.dumps(route['path'])}, stations={json.dumps(stations)};
    function initMap(){{
      const map=new google.maps.Map(document.getElementById('map'),{{zoom:7,center:route[0]}});
      const line=new google.maps.Polyline({{path:route,strokeColor:'#1769aa',strokeWeight:5}});line.setMap(map);
      const bounds=new google.maps.LatLngBounds();route.forEach(p=>bounds.extend(p));
      stations.forEach(s=>{{if(s.lat==null||s.lng==null)return;const pos={{lat:s.lat,lng:s.lng}};bounds.extend(pos);
        const m=new google.maps.Marker({{map,position:pos,title:s.name}});
        const w=new google.maps.InfoWindow({{content:'<b>'+s.name+'</b><br>'+s.address}});
        m.addListener('click',()=>w.open({{anchor:m,map}}));}});
      map.fitBounds(bounds);
    }}
    </script><script async src='https://maps.googleapis.com/maps/api/js?key={key}&callback=initMap'></script>
    </body></html>"""
